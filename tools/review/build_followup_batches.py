"""Decision 100: batches for prompts/dictionary_followup.v1.md (decide / repair / missing). Free, read-only.

    python tools/review/build_followup_batches.py reports/dictionary_review_2026-10-29 review_work_followup

Reads the collector's files (<t>_hold.jsonl, <t>_missing.tsv), the fixes apply-fixes rejected (manual_fixes of the
pipeline DBs, source sol_dictionary_review) and the current entries from dist/content.db. Writes
OUT/<task>_<t>/batches/batch_NNN.txt, items.json (batch → item number → item) and entries.json (key → entry), so
tools/review/azure_review.py --prompt dictionary_followup.v1 --schema followup can run each folder.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANGS = ["en", "tr", "de", "es", "fr"]
DBS = {"en": "pipeline_v2.db", "tr": "pipeline_tr.db", "de": "pipeline_de.db", "es": "pipeline_es.db", "fr": "pipeline_fr.db"}
SOURCE = "sol_dictionary_review"


def word_entries(c: sqlite3.Connection, t: str, lemma: str) -> list[dict]:
    out = []
    for sid, key, pos, cefr, grammar in c.execute(
            "SELECT s.sense_id, s.sense_key, s.pos, s.cefr, s.grammar FROM senses s JOIN words w USING(word_id) "
            "WHERE w.lang=? AND w.lemma=? ORDER BY s.commonness, s.sense_id", (t, lemma)):
        d = (c.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, t)).fetchone() or [""])[0]
        e = (c.execute("SELECT text FROM examples WHERE sense_id=? AND lang=? AND rank=1", (sid, t)).fetchone() or [""])[0]
        trs = {}
        for n, txt in c.execute("SELECT native_lang, text FROM translations WHERE sense_id=? ORDER BY native_lang, rank",
                                (sid,)):
            trs.setdefault(n, []).append(txt)
        gender = (json.loads(grammar) if grammar else {}).get("gender", "")
        out.append(dict(key=f"{lemma}:{key}", pos=pos, cefr=cefr, gender=gender, definition=d, example=e, tr=trs))
    return out


def block(lemma: str, entries: list[dict]) -> str:
    lines = [f"## WORD: {lemma}"]
    for e in entries:
        lines.append(f"[{e['key']}] {e['pos']} · {e['cefr']}" + (f" · gender {e['gender']}" if e["gender"] else ""))
        lines += [f"  definition: {e['definition']}", f"  example: {e['example']}"]
        lines.append("  " + " | ".join(f"{n}: {' / '.join(v)}" for n, v in e["tr"].items()))
    return "\n".join(lines)


def rejected_fixes(t: str) -> list[dict]:
    """The latest rejected fix per key and field that is still not applied."""
    c = sqlite3.connect(f"file:{(ROOT / 'build' / DBS[t]).as_posix()}?mode=ro", uri=True)
    rows = c.execute("SELECT fix_key, field, new_value, problems, reason, status FROM manual_fixes "
                     "WHERE source=? ORDER BY rowid", (SOURCE,)).fetchall()
    c.close()
    last = {}
    for key, field, nv, problems, reason, status in rows:
        last[(key, field)] = (nv, problems, reason, status)
    out = []
    for (key, field), (nv, problems, reason, status) in last.items():
        if status != "rejected" or field.startswith(("definition_", "example_", "native_ok_")):
            continue
        v = json.loads(nv) if nv else {}
        out.append({"key": key, "field": field, "new_value": v.get("new_value", ""), "alternatives": v.get("alternatives", []),
                    "form_used": v.get("form_used", ""), "problems": json.loads(problems) if problems else [],
                    "reason": reason})
    return out


def build(reports: Path, out: Path, words_per_batch: int = 20) -> dict:
    c = sqlite3.connect(f"file:{(ROOT / 'dist' / 'content.db').as_posix()}?mode=ro", uri=True)
    counts = {}
    for t in LANGS:
        hold = [json.loads(x) for x in (reports / f"{t}_hold.jsonl").read_text(encoding="utf-8").splitlines() if x]
        missing = []
        for line in (reports / f"{t}_missing.tsv").read_text(encoding="utf-8").splitlines():
            if line.strip():
                key, value, reason = (line.split("\t") + ["", ""])[:3]
                missing.append({"key": key, "field": "missing_sense", "new_value": value, "reason": reason})
        jobs = {"decide": [{k: x[k] for k in ("key", "field", "new_value", "reason")} for x in hold],
                "repair": rejected_fixes(t), "missing": missing}
        for task, items in jobs.items():
            d = out / f"{task}_{t}"
            (d / "batches").mkdir(parents=True, exist_ok=True)
            by_word: dict[str, list[dict]] = {}
            for x in items:
                by_word.setdefault(x["key"].partition(":")[0], []).append(x)
            entries, item_map, batch, n_words, i = {}, {}, [], 0, 1

            def flush():
                nonlocal batch, n_words, i
                if not batch:
                    return
                name = f"batch_{i:03d}"
                text = [f"TASK: {task}"]
                items_b, num = {}, 0
                for lemma, xs in batch:
                    es = word_entries(c, t, lemma)
                    for e in es:
                        entries[e["key"]] = e
                    text.append(block(lemma, es))
                    for x in xs:
                        num += 1
                        items_b[num] = x
                        text.append("ITEM " + json.dumps({"item": num, **x}, ensure_ascii=False))
                (d / "batches" / f"{name}.txt").write_text("\n\n".join(text) + "\n", encoding="utf-8")
                item_map[name] = items_b
                batch, n_words, i = [], 0, i + 1

            for lemma, xs in by_word.items():
                batch.append((lemma, xs))
                n_words += 1
                if n_words >= words_per_batch:
                    flush()
            flush()
            (d / "entries.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
            (d / "items.json").write_text(json.dumps(item_map, ensure_ascii=False), encoding="utf-8")
            counts[f"{task}_{t}"] = {"items": len(items), "batches": len(item_map)}
    c.close()
    return counts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("reports")
    ap.add_argument("out")
    ap.add_argument("--words", type=int, default=20)
    a = ap.parse_args()
    for k, v in build(Path(a.reports), Path(a.out), a.words).items():
        print(f"{k}: {v['items']} madde, {v['batches']} parti")


if __name__ == "__main__":
    main()
