import json, importlib.util, collections
from pathlib import Path
spec=importlib.util.spec_from_file_location('fl','flaglist.py');fl=importlib.util.module_from_spec(spec);spec.loader.exec_module(fl)
R=Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database/reports/api_sense_review_2026-11-08')
tot=collections.Counter()
for t in ['en','de','tr','es','fr']:
    f=fl.flags(t); fixed={json.loads(l)['key'] for l in open(R/f'claude_api_review_{t}.jsonl',encoding='utf-8') if not json.loads(l)['field'].startswith('native_ok_')}
    for k,v in f.items():
        s=''.join(sorted({x[0] for x in v})); tot[(s,'flag')]+=1
        if k in fixed: tot[(s,'fix')]+=1
for s in sorted({a for a,_ in tot}): print(s, tot[(s,'flag')], tot[(s,'fix')])
