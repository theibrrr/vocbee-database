"""Claude Code subagent review (no Workflow tool): every batch has <batch>.review.json (reviewer) and, when it
proposed fixes, <batch>.verify.json (skeptical second reviewer). This merges them into the results.json that
tools/collect_review.py reads ([{batch, reviewed, fixes, decisions}], same as review_workflow.js).

    python tools/review/merge_agent_results.py review_work_tr        # -> review_work_tr/results.json
"""
import json
import sys
from pathlib import Path

work = Path(sys.argv[1])
index = json.loads((work / "index.json").read_text(encoding="utf-8"))
res_dir = work / "results"
out, missing, unverified = [], [], []
for b in index:
    name = b["batch"]
    rp = res_dir / f"{name}.review.json"
    if not rp.exists():
        missing.append(name)
        continue
    rev = json.loads(rp.read_text(encoding="utf-8"))
    fixes = rev.get("fixes") or []
    decisions = []
    if fixes:
        vp = res_dir / f"{name}.verify.json"
        if vp.exists():
            decisions = json.loads(vp.read_text(encoding="utf-8")).get("decisions") or []
        else:
            unverified.append(name)
    out.append({"batch": name, "reviewed": rev.get("reviewed", 0), "fixes": fixes, "decisions": decisions})
(work / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
senses = sum(b["senses"] for b in index)
reviewed = sum(r["reviewed"] for r in out)
print(f"{len(out)}/{len(index)} parti, {reviewed}/{senses} anlam okundu; "
      f"önerilen {sum(len(r['fixes']) for r in out)}, kabul/düzeltme "
      f"{sum(1 for r in out for d in r['decisions'] if d.get('verdict') != 'reject')}")
if missing:
    print("inceleme yok:", " ".join(missing))
if unverified:
    print("doğrulama yok:", " ".join(unverified))
