import json
from pathlib import Path
W = Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database/review_work_packets/full_2026-11-08')
print('dil|bitmis_parti|taranan_anlam|isaretli_anlam|kelime|oran|ikisi_birden|sadece_sol|sadece_luna')
for t in ['en','de','tr','es','fr']:
    idx = {b['batch']: b['senses'] for b in json.load(open(W/t/'index.json', encoding='utf-8'))}
    sets = {}
    done = None
    for m in ['sol_medium', 'luna_high']:
        d = W/t/f'results_{m}_v5'
        names = {f.name.split('.')[0] for f in d.glob('batch_*.review.json')} if d.exists() else set()
        done = names if done is None else done | names
        sets[m] = names
    flags = {'sol_medium': set(), 'luna_high': set()}
    for m in flags:
        for b in done:
            p = W/t/f'results_{m}_v5'/f'{b}.review.json'
            if not p.exists(): continue
            j = json.load(open(p, encoding='utf-8'))
            for x in j.get('flags', []):
                flags[m].add(x['key'])
    u = flags['sol_medium'] | flags['luna_high']
    both = flags['sol_medium'] & flags['luna_high']
    scanned = sum(idx[b] for b in done)
    words = {k.split(':')[0] for k in u}
    rate = 100*len(u)/scanned if scanned else 0
    print(f"{t}|{len(done)}/{len(idx)}|{scanned}|{len(u)}|{len(words)}|{rate:.2f}%|{len(both)}|{len(flags['sol_medium']-both)}|{len(flags['luna_high']-both)}")
