"""Read-only post-export verification against the pilot's six backups and audit."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from build_sense_packets import load_entries, verify, ro, write_json, TARGETS, PIPELINES
from wabeely.native import fingerprint

def main():
    out=Path(sys.argv[1]);manifest=json.loads((out/'backup_manifest.json').read_text(encoding='utf-8'))
    before=next(x['backup'] for x in manifest['files'] if x.get('source')=='dist\\content.db' or x.get('source')=='dist/content.db')
    c=ro('dist/content.db');old=ro(before)
    assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
    assert not c.execute('pragma foreign_key_check').fetchall()
    checks={}
    for table in ['words','senses']:
        cols='word_id,lang,lemma' if table=='words' else 'sense_id,word_id,sense_key'
        a={tuple(r) for r in c.execute(f'select {cols} from {table}')}
        b={tuple(r) for r in old.execute(f'select {cols} from {table}')}
        assert a==b,(table,'IDs changed');checks[table+'_ids_unchanged']=len(a)
    tables=[r[0] for r in c.execute("select name from sqlite_master where type='table' and name like 'puzzle%'")]
    for table in tables:
        a={tuple(r) for r in c.execute(f'select * from {table}')};b={tuple(r) for r in old.execute(f'select * from {table}')}
        assert a==b,(table,'changed');checks[table+'_unchanged']=len(a)
    registry=hashlib.sha256(Path('data/id_registry.tsv').read_bytes()).hexdigest()
    assert registry==manifest['files'][-1]['id_registry_sha256']
    entries,meta=load_entries('dist/content.db');comparison=verify(entries)
    health={}
    for t in TARGETS:
        p=ro(PIPELINES[t]);defs={(r['sense_id'],r['lang']):r['text'] for r in p.execute('select * from definitions')}
        examples={}
        for r in p.execute('select * from examples order by example_id'):examples.setdefault((r['sense_id'],r['lang']),r['text'])
        translations=defaultdict(list)
        for r in p.execute('select * from translations order by is_primary desc,rowid'):translations[r['sense_id'],r['lang']].append(r['text'])
        nc={(r['sense_id'],r['lang']):dict(r) for r in p.execute('select * from native_content')}
        ids={f"{r['lemma']}:{r['sense_key']}":dict(r) for r in p.execute('select s.*,w.lemma from senses s join words w using(word_id) where w.lang=?',(t,))}
        stats=Counter()
        for k,e in entries[t].items():
            sid=ids[k]['sense_id']
            for n in set(TARGETS)-{t}:
                row=nc.get((sid,n))
                if row is None:stats['missing']+=1;continue
                h=fingerprint(defs[sid,t],examples[sid,t],ids[k]['pos'],translations[sid,n])
                if row['src_hash']!=h:stats['stale']+=1
                if row['flag']:stats['flagged']+=1
                stats['pairs']+=1
        assert not any(stats[s] for s in ['missing','stale','flagged']),(t,stats)
        health[t]=dict(stats);p.close()
    audits=json.loads((out/'application_audit.json').read_text(encoding='utf-8'))
    real=[a for a in audits if not a['field'].startswith('native_ok_')]
    assert all(a['status']=='uygulandı' and a['manual_fix_id'] and a['audited_old_value'] is not None for a in real)
    result=dict(integrity='ok',foreign_key_errors=0,identity_and_puzzles=checks,id_registry_sha256=registry,new_ids=0,
        exported_senses=sum(len(e) for e in entries.values()),native_health=health,pipeline_comparison=comparison,
        applied_content_fields=len(real),native_confirmation_rows=len(audits)-len(real),pending=0,rejected=0,meta=meta,
        content_sha256=hashlib.file_digest(open('dist/content.db','rb'),'sha256').hexdigest())
    write_json(out/'export_verification.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['meta','pipeline_comparison']},ensure_ascii=False))

if __name__=='__main__':main()
