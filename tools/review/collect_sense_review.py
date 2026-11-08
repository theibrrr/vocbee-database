"""Shared Codex/Azure sense review collector. Free; never reads .env or calls APIs.

prepare: validates whole dependent sense groups on disposable pipeline copies;
         writes accepted per-target apply files and retains held/rejected proposals.
excel:   reconciles applied rows with manual_fixes, using its actual old values.
The collector never applies changes to production DBs. Use wabeely apply-fixes.
"""
import argparse
from collections import Counter, defaultdict
import copy
import json
import math
from pathlib import Path
import re
import shutil
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wabeely.config import Config, apply_target, PROJECT_ROOT
from wabeely.fixes import apply_fixes
from wabeely import native
import yaml

TARGETS = ['en','de','tr','es','fr']
FIELD = re.compile(r'^(definition|example|(?:translation|definition|example|native_ok)_(?:en|de|tr|es|fr))$')

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def save(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def jsonl(p,rs): Path(p).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs),encoding='utf-8')
def ro(p):
    c=sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
def config(t,path=None):
    cfg=Config(apply_target(yaml.safe_load((PROJECT_ROOT/'config.yaml').read_text(encoding='utf-8')),t),PROJECT_ROOT)
    if path: cfg.raw=copy.deepcopy(cfg.raw);cfg.raw['paths']['pipeline_db']=str(Path(path).resolve())
    return cfg

def load_findings(path, results_dir=None):
    p=Path(path); rows=[]
    if p.is_file():
        rows=[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
    else:
        if not results_dir:raise ValueError('Azure directory input requires --results-dir (one reviewer only)')
        for t in TARGETS:
            for f in sorted((p/t/results_dir).glob('batch_*.review.json')):
                for row in read(f)['fixes']:
                    if row.get('target') != t:raise ValueError(f'Target mismatch in {f}')
                    rows.append(row)
    seen={}
    for r in rows:
        if r.get('target') not in TARGETS or not FIELD.fullmatch(r.get('field','')):raise ValueError('Unsupported field/target: '+str(r))
        for k in ('key','old_value','new_value','alternatives','form_used','severity','confidence','reason','source'):
            if k not in r:raise ValueError('Missing '+k)
        if r['confidence'] not in ('high','low') or r['severity']!='error':raise ValueError('Invalid confidence/severity')
        ident=(r['target'],r['key'],r['field'])
        if ident in seen and seen[ident]!=r:raise ValueError('Conflicting duplicate '+str(ident))
        seen[ident]=r
    return list(seen.values())

def current_value(c,t,k,f):
    lemma,sk=k.split(':',1)
    row=c.execute('select s.sense_id from senses s join words w using(word_id) where w.lang=? and w.lemma=? and s.sense_key=?',(t,lemma,sk)).fetchone()
    if not row:raise ValueError('Missing sense '+k)
    sid=row[0]
    if f.startswith('native_ok_'):return '',sid
    if f.startswith('translation_'):
        v=c.execute('select text from translations where sense_id=? and lang=? order by is_primary desc,rowid',(sid,f[-2:])).fetchone()
    else:
        n=t if f in ('definition','example') else f[-2:]
        table='definitions' if f.startswith('definition') else 'examples'
        order='' if table=='definitions' else ' order by example_id'
        v=c.execute(f'select text from {table} where sense_id=? and lang=?'+order,(sid,n)).fetchone()
    return (v[0] if v else None),sid

def dependencies(rows,t):
    fields={r['field'] for r in rows}; problems=[]
    required=set(TARGETS)-{t} if fields & {'definition','example'} else set()
    required|={f[-2:] for f in fields if f.startswith('translation_')}
    for n in required:
        if not ({'definition_'+n,'example_'+n}<=fields or 'native_ok_'+n in fields):problems.append('Missing native dependency '+n)
    for n in set(TARGETS)-{t}:
        if (('definition_'+n in fields)^('example_'+n in fields)) and 'native_ok_'+n not in fields:
            problems.append('Native partner not explicitly reviewed: '+n)
    return problems

def prepare(rows,out,scratch):
    out.mkdir(parents=True,exist_ok=True);scratch.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list)
    for r in rows:groups[r['target'],r['key']].append(r)
    statuses={}; candidates=defaultdict(list)
    for (t,k),rs in groups.items():
        if any(r['confidence']!='high' for r in rs):statuses[t,k]=dict(status='held',problems=['low confidence']);continue
        problems=dependencies(rs,t)
        with ro(config(t).path('pipeline_db')) as c:
            for r in rs:
                value,_=current_value(c,t,k,r['field'])
                if value!=r['old_value']:problems.append('old_value mismatch: '+r['field'])
        if problems:statuses[t,k]=dict(status='rejected',problems=problems)
        else:candidates[t].extend(rs)
    for t,rs in candidates.items():
        dbpath=scratch/f'{t}_preflight.db'
        shutil.copyfile(config(t).path('pipeline_db'),dbpath)
        candidate_file=scratch/f'{t}_candidates.jsonl';jsonl(candidate_file,rs)
        with ro(dbpath) as c:before=c.execute('select coalesce(max(fix_id),0) from manual_fixes').fetchone()[0]
        stats=apply_fixes(config(t,dbpath),candidate_file)
        with ro(dbpath) as c:
            bad=defaultdict(list)
            for log in c.execute("select * from manual_fixes where fix_id>? and status!='applied'",(before,)):
                bad[log['fix_key']].append(log['field']+': '+(log['problems'] or log['status']))
            for (tt,k),group in groups.items():
                if tt!=t or (tt,k) in statuses:continue
                _,sid=current_value(c,t,k,group[0]['field'])
                for n in set(TARGETS)-{t}:
                    pair=native.current(c,sid,t,n)
                    if pair is None or pair['flag']:bad[k].append('stale/missing/flagged native pair '+n)
                statuses[t,k]=dict(status='rejected' if bad[k] else 'ready',problems=bad[k])
        print(t,stats)
    accepted=[]; decisions=[]
    for (t,k),rs in groups.items():
        d=statuses[t,k];decisions.append(dict(target=t,key=k,**d))
        if d['status']=='ready':accepted.extend(rs)
    for t in TARGETS:jsonl(out/f'{t}_apply.jsonl',[r for r in accepted if r['target']==t])
    save(out/'preflight.json',decisions);jsonl(out/'normalized_findings.jsonl',rows)
    return decisions

def excel(rows,out,selection,since):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment,Font,PatternFill
    from openpyxl.utils import get_column_letter
    decisions={(r['target'],r['key']):r for r in read(out/'preflight.json')}
    seeds={(s['target'],s['key']) for s in read(selection)['seeds']}
    wb=Workbook();summary=wb.active;summary.title='Özet'
    summary.append(['Hedef','İçerik düzeltmesi','Uygulandı','Bekliyor','Kontrolden geçemedi','Tohum alanı'])
    audit=[]
    for t in TARGETS:
        ws=wb.create_sheet(t.upper());ws.append(['hedef → ana dil','kelime','anlam anahtarı','alan','önceki','yeni','gerekçe','güven','durum','tohum mu'])
        with ro(config(t).path('pipeline_db')) as c:
            for r in [x for x in rows if x['target']==t]:
                d=decisions[t,r['key']];status='bekliyor' if d['status']=='held' else 'kontrolden geçemedi'
                old=r['old_value'];log=None
                if d['status']=='ready':
                    logs=c.execute('select * from manual_fixes where source=? and fix_key=? and field=? and applied_at>=? order by fix_id desc',(r['source'],r['key'],r['field'],since)).fetchall()
                    log=next((l for l in logs if json.loads(l['new_value']).get('new_value')==r['new_value']),None)
                    if log and log['status']=='applied':
                        status='uygulandı';old=json.loads(log['old_value']) if log['old_value'] else None
                        if isinstance(old,dict) and not r['field'].startswith('native_ok_'):
                            old=old.get('definition' if r['field'].startswith('definition_') else 'example',old)
                    elif r['field'].startswith('native_ok_'):
                        _,sid=current_value(c,t,r['key'],r['field']);pair=native.current(c,sid,t,r['field'][-2:])
                        if pair and not pair['flag']:status='uygulandı';old='Doğrulandı; değişiklik gerekmiyor'
                    else:status='bekliyor'
                seed=(t,r['key']) in seeds
                a=dict(**r,status=status,audited_old_value=old,seed=seed,manual_fix_id=log['fix_id'] if log else None,problems=d['problems'])
                audit.append(a)
                n=r['field'][-2:] if '_' in r['field'] else t
                def cell(v):return json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v
                new=([r['new_value']]+r['alternatives']) if r['field'].startswith('translation_') else r['new_value']
                # Store all dictionary strings as literal text, never as Excel formulas.
                vals=[f'{t} → {n}',r['key'].split(':',1)[0],r['key'],r['field'],cell(old),cell(new),r['reason'],r['confidence'],status,'evet' if seed else 'hayır']
                ws.append(vals)
                for cc in ws[ws.max_row]:
                    if isinstance(cc.value,str):cc.data_type='s'
        content=[a for a in audit if a['target']==t and not a['field'].startswith('native_ok_')]
        counts=Counter(a['status'] for a in content)
        summary.append([t.upper(),len(content),counts['uygulandı'],counts['bekliyor'],counts['kontrolden geçemedi'],sum(a['seed'] for a in content)])
    for ws in wb:
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        widths=[22,24,46,24,64,64,70,12,27,12] if ws!=summary else [16,24,18,18,27,20]
        for i,width in enumerate(widths,1):ws.column_dimensions[get_column_letter(i)].width=width
        ws.row_dimensions[1].height=26
        for c in ws[1]:
            c.font=Font(name='Calibri',bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='25475B')
            c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
        for row in ws.iter_rows(min_row=2):
            lines=max(sum(max(1,math.ceil(len(line)/(widths[c.column-1]*0.85))) for line in str(c.value or '').split('\n')) for c in row)
            ws.row_dimensions[row[0].row].height=max(24,lines*15+8)
            for c in row:c.alignment=Alignment(vertical='top',wrap_text=True);c.font=Font(name='Calibri',size=11)
        ws.sheet_view.showGridLines=False
    wb.save(out/'changes.xlsx');save(out/'application_audit.json',audit)
    return audit

def main():
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('out');p.add_argument('--results-dir')
    p.add_argument('--prepare',action='store_true');p.add_argument('--excel',action='store_true');p.add_argument('--scratch',default='build/sense_review_preflight')
    p.add_argument('--selection');p.add_argument('--since',default='2026-11-08T00:00:00Z')
    a=p.parse_args();rows=load_findings(a.input,a.results_dir);out=Path(a.out)
    if a.prepare:prepare(rows,out,Path(a.scratch))
    if a.excel:
        if not a.selection:p.error('--excel requires --selection')
        excel(rows,out,a.selection,a.since)
    if not(a.prepare or a.excel):p.error('Choose --prepare and/or --excel')

if __name__=='__main__':main()
