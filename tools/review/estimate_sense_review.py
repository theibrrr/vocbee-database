"""Free cost scenario: actual full packets for Luna, hypothetical flagged packets for Sol.

No model calls, config secret loading or DB writes. Flag rates are a Codex pilot
scenario, NOT measured Luna output. Whole-word dummy packets are only cost inputs.
"""
import argparse
from contextlib import redirect_stdout
import io
import math
from pathlib import Path
import random
from collections import defaultdict
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from build_sense_packets import batches, read_json, write_json, TARGETS
from collect_sense_review import config, load_findings
from azure_review import estimate

def main():
    p=argparse.ArgumentParser();p.add_argument('full_work');p.add_argument('findings');p.add_argument('selection');p.add_argument('scenario_work');p.add_argument('output')
    a=p.parse_args();full=Path(a.full_work);scenario=Path(a.scenario_work)
    rows=load_findings(a.findings);selection=read_json(a.selection)
    seeds={(s['target'],s['key']) for s in selection['seeds']}
    result=dict(service_tier='flex',assumption='Sol flagged-sense rates equal final Codex pilot rates; actual Luna flags are unknown. No paid calls.',targets={})
    for t in TARGETS:
        entries=read_json(full/t/'entries.json')
        flags={r['key'] for r in rows if r['target']==t and not r['field'].startswith('native_ok_') and (t,r['key']) not in seeds}
        size=len(selection['targets'][t]['keys']);desired=math.ceil(len(entries)*len(flags)/size)
        groups=defaultdict(list)
        for k,e in entries.items():groups[e['lemma']].append(k)
        words=sorted(groups);random.Random(20261108).shuffle(words);chosen=[]
        for word in words:
            if len(chosen)>=desired:break
            chosen.extend(groups[word])
        dest=scenario/t
        if dest.exists():raise FileExistsError(dest)
        batches(dest,{k:entries[k] for k in chosen})
        output=io.StringIO()
        with redirect_stdout(output):
            luna=estimate(config(t),full/t,'luna','flex','sense_packet_review.v1',None,'v4')
            sol=estimate(config(t),dest,'sol','flex','sense_packet_review.v1',None,'v4') if chosen else 0
        print(output.getvalue(),end='')
        result['targets'][t]=dict(senses=len(entries),pilot_flagged=len(flags),pilot_size=size,assumed_sol_senses=len(chosen),luna_usd=luna,sol_usd=sol,estimate_only_output=output.getvalue())
    result['luna_usd']=sum(x['luna_usd'] for x in result['targets'].values())
    result['sol_usd']=sum(x['sol_usd'] for x in result['targets'].values())
    result['total_usd']=result['luna_usd']+result['sol_usd'];result['with_15pct_retry_allowance_usd']=result['total_usd']*1.15
    write_json(a.output,result)

if __name__=='__main__':main()
