"""Build ordered flag list per target and print chunks. usage: flaglist.py T START N"""
import json, sys
from pathlib import Path
from collections import defaultdict
ROOT = Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database')
W = ROOT/'review_work_packets/full_2026-11-08'
def flags(t):
    out = defaultdict(list)
    for m, tag in (('sol_medium', 'S'), ('luna_high', 'L')):
        for f in sorted((W/t/f'results_{m}_v5').glob('batch_*.review.json')):
            for x in json.load(open(f, encoding='utf-8')).get('flags', []):
                out[x['key']].append((tag, ','.join(x['fields']), x['confidence'], x['problem']))
    for g in json.load(open(ROOT/'reports/api_sense_review_2026-11-08/german_fragments.json', encoding='utf-8')):
        if g['target'] == t:
            fld = ('definition_' if g['table'] == 'definitions' else 'example_') + g['native']
            out[g['key']].append(('G', fld, 'high', 'German fragment: ' + g['text']))
    return out
if __name__ == '__main__':
    t, start, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    e = json.load(open(W/t/'entries.json', encoding='utf-8'))
    fl = flags(t)
    keys = [k for k in e if k in fl]
    bylemma = defaultdict(list)
    for k, v in e.items(): bylemma[v['lemma']].append(k)
    print(f'# {t}: {len(keys)} flagged; showing {start}-{start+n-1}')
    for i, k in enumerate(keys[start:start+n], start):
        v = e[k]
        print(f"\n[{i}] {k} {v['pos']} {v['cefr']}")
        sib = [s for s in bylemma[v['lemma']] if s != k][:4]
        if sib: print('  siblings: ' + ' | '.join(f"{s.split(':',1)[1]}={e[s]['definition'][:60]}" for s in sib))
        print(f"  T def: {v['definition']}\n  T ex: {v['example']}")
        fields = ','.join(x[1] for x in fl[k])
        full = {l for l in v['natives'] if l in fields}
        if not full or any(f in ('definition','example','') for f in fields.split(',')): full = set(v['natives'])
        for lang, nv in v['natives'].items():
            if lang in full:
                print(f"  {lang}: {' / '.join(nv['translations'])} | def: {nv['definition']} | ex: {nv['example']}")
            else:
                print(f"  {lang}: {' / '.join(nv['translations'])}")
        for tag, fld, c, p in fl[k]:
            print(f"  >{tag} {fld} {c[0]}: {p}")
