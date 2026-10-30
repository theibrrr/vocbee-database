"""Decision 98: Sol's dictionary review (prompts/dictionary_review.v2.md) → files for apply-fixes and for Claude. Free.

    python tools/review/collect_dictionary_review.py review_work_dict_full reports/dictionary_review_2026-10-29

Per target <t> in OUT:
- <t>_apply.jsonl   fixes applied right away with `python -m wabeely apply-fixes OUT/<t>_apply.jsonl --target <t>`:
                    definition, example, translation_<xx>, pos, gender, cefr, game_eligible "false". All reversible:
                    apply-fixes logs the old value in manual_fixes.
- <t>_hold.jsonl    drop_sense and headword: not applied; Claude decides on each (a drop deletes the sense's texts,
                    a headword changes the word's identity, its ids and puzzles).
- <t>_missing.tsv   missing_sense proposals (key, value, reason): a later generation job.
- <t>_rejected_notes.jsonl  Luna's notes that Sol rejected, with Luna's proposal (for Claude's sample).
- summary.json      counts per target and field.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

APPLY = {"definition", "example", "pos", "gender", "cefr", "game_eligible"}
HOLD = {"drop_sense", "headword"}
SOURCE = "sol_dictionary_review"
SENSE_SPLIT = re.compile(r"\n|;\s*(?=(?:noun|verb|adjective|adverb|pronoun|preposition|conjunction|determiner|numeral|"
                         r"interjection|modal|particle),\s*(?:A1|A2|B1|B2|C1|C2)\b)")


def collect(work: Path, out: Path, sol_dir: str = "results_sol_medium_v2",
            luna_dir: str = "results_luna_medium_v1") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for d in sorted(p for p in work.iterdir() if (p / "batches").is_dir()):
        t = d.name
        entries = json.loads((d / "entries.json").read_text(encoding="utf-8"))
        apply, hold, missing, rejected, skipped = [], [], [], [], Counter()
        fields, verdicts = Counter(), Counter()
        batches = sorted((d / sol_dir).glob("batch_*.review.json"))
        for f in batches:
            j = json.loads(f.read_text(encoding="utf-8"))
            for x in j["fixes"]:
                field = x["field"]
                fields[field] += 1
                if x["key"] not in entries:
                    skipped["unknown key"] += 1
                    continue
                fix = {k: x[k] for k in ("key", "field", "new_value", "alternatives", "form_used", "severity", "reason")}
                fix["source"] = SOURCE
                if field == "missing_sense":
                    # one line per sense: Sol sometimes joins two with a newline or "; noun, B1: …"
                    reason = " ".join(x["reason"].split())
                    for part in SENSE_SPLIT.split(x["new_value"]):
                        if part.strip():
                            missing.append(f"{x['key']}\t{' '.join(part.split())}\t{reason}")
                elif field in HOLD:
                    hold.append(fix)
                elif field == "game_eligible" and x["new_value"].lower() not in ("false", "0"):
                    skipped["game_eligible true"] += 1
                elif field in APPLY or (field.startswith("translation_") and len(field) == len("translation_xx")):
                    apply.append(fix)
                else:
                    skipped[f"field {field}"] += 1
            luna = {}
            lf = d / luna_dir / f.name
            if lf.exists():
                luna = {(x["key"], x["field"]): x for x in json.loads(lf.read_text(encoding="utf-8"))["fixes"]}
            for x in j.get("note_decisions", []):
                verdicts[x["verdict"]] += 1
                if x["verdict"] == "reject" and (x["key"], x["field"]) in luna:
                    rejected.append({"luna": luna[(x["key"], x["field"])], "sol_reason": x["reason"]})
        (out / f"{t}_apply.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in apply),
                                              encoding="utf-8")
        (out / f"{t}_hold.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in hold),
                                             encoding="utf-8")
        (out / f"{t}_missing.tsv").write_text("".join(m + "\n" for m in missing), encoding="utf-8")
        (out / f"{t}_rejected_notes.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rejected), encoding="utf-8")
        summary[t] = {"senses": len(entries), "batches_done": len(batches),
                      "batches": len(list((d / "batches").glob("batch_*.txt"))),
                      "apply": len(apply), "hold": len(hold), "missing_sense": len(missing),
                      "notes_accepted": verdicts["accept"], "notes_rejected": verdicts["reject"],
                      "fields": dict(fields), "skipped": dict(skipped)}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("out")
    a = ap.parse_args()
    s = collect(Path(a.work), Path(a.out))
    for t, v in s.items():
        print(f"{t}: {v['batches_done']}/{v['batches']} parti, {v['senses']} anlam | uygula {v['apply']}, "
              f"bekleyen {v['hold']} (silme/başlık), eksik anlam {v['missing_sense']} | Luna notu kabul "
              f"{v['notes_accepted']}, ret {v['notes_rejected']} | atlanan {v['skipped']}")


if __name__ == "__main__":
    main()
