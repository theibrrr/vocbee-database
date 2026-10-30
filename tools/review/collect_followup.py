"""Decision 100: Sol's follow-up decisions (prompts/dictionary_followup.v2.md) → apply-fixes files and Claude's list. Free.

    python tools/review/collect_followup.py review_work_followup reports/dictionary_followup_2026-10-30

Per target <t> in OUT:
- <t>_apply.jsonl     "high" decisions apply-fixes can apply: accepted drop_sense, amended repairs (definition,
                      example, translation_<xx>). Apply with `python -m wabeely --target <t> apply-fixes …`.
- <t>_headword.jsonl  "high" accepted / amended headword changes (applied by tools/review/apply_headwords.py).
- <t>_missing.tsv     "high" accepted / amended missing senses (key, "pos, CEFR: gloss", reason): generated later.
- <t>_low.jsonl       every "low" decision with its item, for Claude.
- summary.json        counts.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

SOURCE = "sol_dictionary_followup"
RESULTS = "results_sol_medium_v2"


def collect(work: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    summary: dict[str, Counter] = {}

    def add(t: str, kind: str, line: str) -> None:
        files.setdefault((t, kind), []).append(line)

    for d in sorted(p for p in work.iterdir() if (p / "batches").is_dir()):
        task, t = d.name.split("_", 1)
        items = json.loads((d / "items.json").read_text(encoding="utf-8"))
        c = summary.setdefault(t, Counter())
        for f in sorted((d / RESULTS).glob("batch_*.decisions.json")):
            batch = f.name.split(".")[0]
            for x in json.loads(f.read_text(encoding="utf-8"))["decisions"]:
                it = items.get(batch, {}).get(str(x["item"]))
                if it is None or it["key"] != x["key"]:
                    c[f"{task} item mismatch"] += 1
                    continue
                c[f"{task} {x['verdict']} {x['confidence']}"] += 1
                if x["confidence"] == "low":
                    add(t, "low", json.dumps({"task": task, "item": it, "decision": x}, ensure_ascii=False))
                    continue
                if x["verdict"] == "reject":
                    continue
                field = it["field"]
                fix = {"key": x["key"], "field": field, "new_value": x["new_value"], "alternatives": x["alternatives"],
                       "form_used": x["form_used"], "severity": "error", "reason": x["reason"], "source": SOURCE}
                if task == "missing":
                    add(t, "missing", f"{x['key']}\t{' '.join(x['new_value'].split())}\t{' '.join(x['reason'].split())}")
                elif field == "headword":
                    add(t, "headword", json.dumps(fix, ensure_ascii=False))
                elif task == "decide" and field == "drop_sense" and x["verdict"] == "accept":
                    fix["new_value"] = ""
                    add(t, "apply", json.dumps(fix, ensure_ascii=False))
                elif task == "repair":
                    add(t, "apply", json.dumps(fix, ensure_ascii=False))
    ext = {"apply": "jsonl", "headword": "jsonl", "low": "jsonl", "missing": "tsv"}
    for t in summary:
        for kind, e in ext.items():
            (out / f"{t}_{kind}.{e}").write_text("".join(x + "\n" for x in files.get((t, kind), [])), encoding="utf-8")
    result = {t: dict(sorted(v.items())) for t, v in summary.items()}
    (out / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return {t: {k: len(files.get((t, k), [])) for k in ext} for t in summary}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("out")
    a = ap.parse_args()
    for t, v in collect(Path(a.work), Path(a.out)).items():
        print(f"{t}: uygula {v['apply']}, başlık {v['headword']}, eksik anlam {v['missing']}, emin değil {v['low']}")


if __name__ == "__main__":
    main()
