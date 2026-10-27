"""Queue-agent decisions (AGENT_QUEUE.md) → a fixes JSONL for `apply-fixes` + a review CSV for `review --import`.

    python tools/review/apply_queue_decisions.py review_work_tr_queue reports/claude_fixes_tr_queue.jsonl review/queue_tr.csv

Edits and drops go through apply-fixes (language-aware checks, form_used kept, drop_sense deletes the sense and its
queue rows). The review CSV then closes the remaining queue rows: content/translation "accept" (after the fix the
current text is the agent's text), sense "accept" (with cefr / game_eligible) or "reject".
Translation edits go to field translation_<lang> (the item's language: German queues hold en, tr and de items);
gender edits (German nouns) to field gender. A "reject" of a non-sense item is not a valid answer: it is reported and the
queue row stays open.
Order: apply-fixes first, then review --import.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from wabeely.review import COLUMNS  # noqa: E402

work, fixes_out, csv_out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
items = json.loads((work / "queue_items.json").read_text(encoding="utf-8"))
decisions = {}
for p in sorted((work / "results").glob("*.json")):
    for d in json.loads(p.read_text(encoding="utf-8"))["decisions"]:
        decisions[str(d["review_id"])] = d
missing = [rid for rid in items if rid not in decisions]

fixes, rows, n = [], [], {"accept": 0, "edit": 0, "drop": 0, "reject": 0}
invalid = []
for rid, it in items.items():
    d = decisions.get(rid)
    if not d:
        continue
    dec = (d.get("decision") or "").lower()
    key = f"{it['lemma']}:{it['sense_key']}"
    base = {"severity": "error", "reason": d.get("reason", ""), "source": "claude_review_queue"}
    row = {c: "" for c in COLUMNS}
    row.update(review_id=rid, kind=it["kind"], lemma=it["lemma"], sense_key=it["sense_key"])
    if it["kind"] == "sense":
        if dec == "accept":
            row.update(decision="accept", cefr=d.get("cefr", ""), game_eligible=str(d.get("game_eligible", "")))
        else:
            dec = "reject"
            row["decision"] = "reject"
        rows.append(row)
    elif dec == "reject":
        invalid.append(rid)
        continue
    elif dec == "drop":
        fixes.append({"key": key, "field": "drop_sense", "new_value": "", **base})
    elif dec == "edit" and it["kind"] == "content":
        if (d.get("definition") or "").strip():
            fixes.append({"key": key, "field": "definition", "new_value": d["definition"].strip(), **base})
        if (d.get("example") or "").strip():
            fixes.append({"key": key, "field": "example", "new_value": d["example"].strip(),
                          "form_used": (d.get("form_used") or "").strip(), **base})
        row["decision"] = "accept"
        rows.append(row)
    elif dec == "edit" and it["kind"] == "translation":
        lang = it.get("lang") or d.get("lang")
        fixes.append({"key": key, "field": f"translation_{lang}" if lang else "translation",
                      "new_value": (d.get("translation") or "").strip(), "alternatives": d.get("alternatives") or [], **base})
        row["decision"] = "accept"
        rows.append(row)
    elif dec == "edit" and it["kind"] == "gender":
        g = (d.get("gender") or "").strip().lower()
        if g not in ("m", "f", "n"):
            invalid.append(rid)
            continue
        fixes.append({"key": key, "field": "gender", "new_value": g, **base})
        row["decision"] = "accept"
        rows.append(row)
    else:
        dec = "accept"
        row["decision"] = "accept"
        rows.append(row)
    n[dec] = n.get(dec, 0) + 1

fixes_out.parent.mkdir(parents=True, exist_ok=True)
fixes_out.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in fixes), encoding="utf-8")
csv_out.parent.mkdir(parents=True, exist_ok=True)
with open(csv_out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter=";", quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(rows)
print(f"kararlar: {n}; düzeltme satırı {len(fixes)} -> {fixes_out}; kuyruk satırı {len(rows)} -> {csv_out}")
if invalid:
    print("geçersiz karar (kuyrukta açık kalır):", invalid)
if missing:
    print("karar yok:", missing[:20], "…" if len(missing) > 20 else "")
