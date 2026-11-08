"""Read-only sense packets, frozen stratified whole-word pilot and export comparison.

python tools/review/build_sense_packets.py --out review_work_packets/pilot_2026-11-08 --pilot 200
Omit --pilot for the full database. No config loader, secrets, network or paid calls.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import sqlite3

TARGETS = ['en', 'de', 'tr', 'es', 'fr']
PIPELINES = {t: Path('build') / ('pipeline_v2.db' if t == 'en' else f'pipeline_{t}.db') for t in TARGETS}
LEVELS = ['A1', 'A2', 'B1', 'B2', 'C1']

def read_json(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def write_json(p, value):
    Path(p).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def ro(p):
    c = sqlite3.connect(Path(p).resolve().as_uri() + '?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    return c

def load_entries(path):
    c = ro(path)
    definitions = {(r['sense_id'], r['lang']): r['text'] for r in c.execute('select * from definitions')}
    examples = {(r['sense_id'], r['lang']): dict(r) for r in c.execute('select * from examples where rank=1')}
    translations = defaultdict(list)
    for r in c.execute('select * from translations order by rank'):
        translations[r['sense_id'], r['native_lang']].append(r['text'])
    entries = {t: {} for t in TARGETS}
    for r in c.execute("select s.*,w.lang,w.lemma from senses s join words w using(word_id) where s.status='active' order by w.lemma,s.commonness,s.sense_key"):
        sid, t = r['sense_id'], r['lang']
        e = {k: r[k] for k in ['lemma', 'sense_key', 'pos', 'cefr', 'sense_id']}
        e.update(target=t, key=f"{r['lemma']}:{r['sense_key']}", definition=definitions[sid,t], example=examples[sid,t]['text'])
        e['natives'] = {}
        for n in TARGETS:
            if n != t:
                ex = examples[sid,n]
                e['natives'][n] = dict(translations=translations[sid,n], definition=definitions[sid,n], example=ex['text'], highlights=ex['highlights'])
        entries[t][e['key']] = e
    meta = dict(c.execute('select key,value from meta'))
    c.close()
    return entries, meta

def verify(entries):
    result = {}
    for t in TARGETS:
        c = ro(PIPELINES[t])
        ids = {f"{r['lemma']}:{r['sense_key']}": r for r in c.execute('select s.*,w.lemma from senses s join words w using(word_id) where w.lang=?', (t,))}
        ds = {(r['sense_id'],r['lang']):r['text'] for r in c.execute('select * from definitions')}
        es = {}
        for r in c.execute('select * from examples order by example_id'):
            es.setdefault((r['sense_id'],r['lang']),r['text'])
        trs = defaultdict(list)
        for r in c.execute('select * from translations order by is_primary desc,rowid'):
            trs[r['sense_id'],r['lang']].append(r['text'])
        mismatches = []; export_case_normalizations = []
        for key,e in entries[t].items():
            r = ids.get(key)
            if r is None:
                mismatches.append([key,'missing']); continue
            sid = r['sense_id']
            for field in ['pos','cefr']:
                if e[field] != r[field]: mismatches.append([key,field])
            for n in TARGETS:
                block = e if n == t else e['natives'][n]
                if ds.get((sid,n)) != block['definition']:
                    raw = ds.get((sid,n)) or ''
                    if n == t and raw.casefold() == block['definition'].casefold():
                        export_case_normalizations.append(key)
                    else: mismatches.append([key,n,'definition'])
                if es.get((sid,n)) != block['example']: mismatches.append([key,n,'example'])
                if n != t:
                    a,b = trs[sid,n],block['translations']
                    if not a or a[0] != b[0] or set(a) != set(b): mismatches.append([key,n,'translations'])
        result[t] = dict(senses=len(entries[t]), mismatches=mismatches, export_case_normalizations=export_case_normalizations, pipeline=str(PIPELINES[t]), size=PIPELINES[t].stat().st_size)
        c.close()
    if any(x['mismatches'] for x in result.values()):
        raise ValueError(json.dumps(result,ensure_ascii=False))
    return result

def seeds():
    found = read_json('reports/native_full_v8_2026-10-31/random_1pct_2026-10-31/findings.json')
    out = [('de','geben:exist_there_is')]
    for f in found:
        if f['decision']['verdict'] == 'error':
            r = f['original']; out.append((r['target'],f"{r['lemma']}:{r['sense_key']}"))
    return out

def select(entries, count, seed, excluded):
    rng = random.Random(seed)
    levels = Counter(e['cefr'] for e in entries.values() if e['lemma'] not in excluded)
    exact = {l: count*levels[l]/sum(levels.values()) for l in LEVELS}
    quota = {l:int(exact[l]) for l in LEVELS}
    for l in sorted(LEVELS,key=lambda l:-(exact[l]-quota[l]))[:count-sum(quota.values())]: quota[l]+=1
    groups = defaultdict(list)
    for k,e in entries.items():
        if e['lemma'] not in excluded: groups[e['lemma']].append(k)
    words = sorted(groups); rng.shuffle(words)
    remaining = quota.copy(); chosen=[]
    for word in words:
        need = Counter(entries[k]['cefr'] for k in groups[word])
        if all(need[l] <= remaining[l] for l in need):
            chosen.extend(groups[word])
            for l in need: remaining[l]-=need[l]
        if not any(remaining.values()): break
    if any(remaining.values()): raise ValueError(f'Cannot fill whole-word quotas: {remaining}')
    return chosen,quota

def block(lemma, keys, entries):
    lines=[f'## WORD: {lemma}']
    for key in keys:
        e=entries[key]
        lines.extend([f"[{key}] {e['pos']} · {e['cefr']}",f"  target definition: {e['definition']}",f"  target example: {e['example']}"])
        for n,x in e['natives'].items():
            lines.append(f"  {n}: {' / '.join(x['translations'])} | def: {x['definition']} | ex: {x['example']}")
    return '\n'.join(lines)

def batches(out, entries, size=20):
    (out/'batches').mkdir(parents=True,exist_ok=True)
    if list((out/'batches').glob('*.txt')): raise FileExistsError(out)
    groups=defaultdict(list)
    for k,e in entries.items(): groups[e['lemma']].append(k)
    index=[]; cur=[]; keys=[]
    def flush():
        if not keys: return
        name=f'batch_{len(index)+1:03d}'
        text=f"TARGET: {next(iter(entries.values()))['target']}\n\n"+'\n\n'.join(cur)+'\n'
        (out/'batches'/f'{name}.txt').write_text(text,encoding='utf-8')
        index.append(dict(batch=name,senses=len(keys),keys=keys.copy(),sha256=hashlib.sha256(text.encode()).hexdigest()))
        cur.clear(); keys.clear()
    for word,ks in groups.items():
        if keys and len(keys)+len(ks)>size: flush()
        cur.append(block(word,ks,entries)); keys.extend(ks)
    flush()
    write_json(out/'entries.json',entries); write_json(out/'index.json',index)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default='dist/content.db'); p.add_argument('--out',required=True)
    p.add_argument('--pilot',type=int); p.add_argument('--seed',type=int,default=20261108); p.add_argument('--size',type=int,default=20)
    a=p.parse_args(); out=Path(a.out)
    if out.exists(): raise FileExistsError('Frozen work directory already exists: '+str(out))
    entries,meta=load_entries(a.db); verification=verify(entries)
    known=seeds(); selection=dict(seed=a.seed,created_at=datetime.now(timezone.utc).isoformat(),meta=meta,verification=verification,
        content_sha256=hashlib.file_digest(open(a.db,'rb'),'sha256').hexdigest(),targets={},seeds=[dict(target=t,key=k) for t,k in known])
    for t in TARGETS:
        excluded={'Mond','lighthouse'}|{k.partition(':')[0] for tt,k in known if tt==t}
        ks,quotas=select(entries[t],a.pilot,a.seed+TARGETS.index(t),excluded) if a.pilot else (list(entries[t]),{})
        selection['targets'][t]=dict(keys=ks,quotas=quotas)
    out.mkdir(parents=True)
    write_json(out/'selection.json',selection)  # Freeze before writing/reading any packet.
    for t in TARGETS:
        ks=selection['targets'][t]['keys']; batches(out/t,{k:entries[t][k] for k in ks},a.size)
        if a.pilot:
            ss={k:entries[t][k] for tt,k in known if tt==t}
            if ss: batches(out/'seeds'/t,ss,a.size)
    print(json.dumps({t:len(selection['targets'][t]['keys']) for t in TARGETS}))

if __name__=='__main__': main()
