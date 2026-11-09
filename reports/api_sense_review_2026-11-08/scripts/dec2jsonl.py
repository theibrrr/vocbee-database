"""decisions/<t>.txt -> claude_api_review_<t>.jsonl (+ auto native_ok partners). usage: dec2jsonl.py T [T...]"""
import json, sys, importlib.util
from pathlib import Path
from collections import defaultdict
ROOT = Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database')
R = ROOT/'reports/api_sense_review_2026-11-08'
spec = importlib.util.spec_from_file_location('fl', Path(__file__).parent/'flaglist.py'); fl = importlib.util.module_from_spec(spec); spec.loader.exec_module(fl)
LANGS = ['en','de','tr','es','fr']
for t in sys.argv[1:]:
    e = json.load(open(fl.W/t/'entries.json', encoding='utf-8'))
    flags = fl.flags(t); keys = [k for k in e if k in flags]
    rows = defaultdict(list); seen = set()
    for line in open(R/'decisions'/f'{t}.txt', encoding='utf-8'):
        if not line.strip(): continue
        p = line.rstrip('\n').split('|'); i = int(p[0]); seen.add(i); k = keys[i]
        if p[1] == 'no': continue
        assert p[1] == 'fix', line
        field, new = p[2], p[3]; alts = [a.strip() for a in p[4].split(';') if a.strip()]
        form = p[5] if len(p) > 6 else ''
        v = e[k]
        if field in ('definition', 'example'): old = v[field]
        else:
            n = v['natives'][field[-2:]]
            old = n['translations'][0] if field.startswith('translation_') else n[field.split('_')[0]]
        if not field.startswith('translation_'): alts = []
        rows[k].append(dict(key=k, target=t, field=field, old_value=old, new_value=new, alternatives=alts,
                            form_used=form, severity='error', confidence='high', reason=p[-1], source='claude_api_sense_review'))
    missing = set(range(len(keys))) - seen
    assert not missing, f'{t}: undecided {sorted(missing)[:10]}'
    out = []
    for k, rs in rows.items():
        fields = {r['field'] for r in rs}
        need = set(l for l in LANGS if l != t) if fields & {'definition','example'} else set()
        need |= {f[-2:] for f in fields if f.startswith(('translation_','definition_','example_'))}
        for n in sorted(need):
            if not {'definition_'+n, 'example_'+n} <= fields:
                rs.append(dict(key=k, target=t, field='native_ok_'+n, old_value='', new_value='true', alternatives=[], form_used='',
                               severity='error', confidence='high', reason='Partner texts read and correct.', source='claude_api_sense_review'))
        out.extend(rs)
    (R/f'claude_api_review_{t}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in out), encoding='utf-8')
    print(t, 'flagged', len(keys), 'fixed senses', len(rows), 'rows', len(out))
