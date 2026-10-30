"""Decision 101: add the missing senses Sol accepted (decision 100) as new senses of existing words. Free; the
content (definition, example, translations into the four other languages) comes from the ordinary paid pipeline
afterwards: `python -m wabeely --target <t> run` only works on senses whose content stage is pending.

    python tools/add_missing_senses.py reports/dictionary_followup_2026-10-30 --target es --limit 20     # dry run
    python tools/add_missing_senses.py reports/dictionary_followup_2026-10-30 --target es --limit 20 --yes

Reads <reports>/<t>_missing.tsv (key, "<pos>, <CEFR>: <English gloss>", reason). A line is skipped when the word is
not in the pipeline DB, the part of speech or level is not valid, or the word already has a sense with the same part
of speech and nearly the same gloss. The new sense gets a sense_key made from its gloss, commonness after the word's
existing senses, game_eligible 1 (export still decides by the wheel), and a manual_fixes row (field add_sense,
source sol_dictionary_followup) so it can be traced and undone. Lines already added are skipped, so a re-run is safe.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely import db  # noqa: E402
from wabeely.config import load_config  # noqa: E402
from wabeely.lang import COMMON_POS  # noqa: E402
from wabeely.stages.senses import insert_approved_sense  # noqa: E402

SOURCE = "sol_dictionary_followup"
LINE = re.compile(r"^\s*([a-z]+)\s*,\s*(A1|A2|B1|B2|C1)\s*:\s*(.+?)\s*$")
STOP = {"a", "an", "the", "of", "to", "or", "and", "in", "on", "for", "with", "that", "which", "who", "is", "be",
        "used", "as", "by", "at", "from", "something", "someone", "especially", "into", "its", "their", "your"}


def toks(text: str) -> list[str]:
    return re.findall(r"[a-z]+", text.lower())


def sense_key_for(gloss: str, taken: set[str]) -> str:
    words = [w for w in toks(gloss) if w not in STOP][:3] or toks(gloss)[:3] or ["sense"]
    base = "_".join(words)
    key, n = base, 2
    while key in taken:
        key, n = f"{base}_{n}", n + 1
    return key


def similar(a: str, b: str) -> bool:
    x, y = set(toks(a)) - STOP, set(toks(b)) - STOP
    return bool(x and y) and len(x & y) / len(x | y) >= 0.6


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("reports")
    ap.add_argument("--target", required=True)
    ap.add_argument("--limit", type=int, help="only the first N usable lines (pilot)")
    ap.add_argument("--yes", action="store_true", help="write to the pipeline DB (default: dry run)")
    a = ap.parse_args()
    cfg = load_config(target=a.target)
    conn = db.connect(cfg.path("pipeline_db"))
    levels = set(cfg.cefr_levels)
    done_keys = {r[0] for r in conn.execute(
        "SELECT fix_key FROM manual_fixes WHERE source=? AND field='add_sense' AND status='applied'", (SOURCE,))}
    added, skipped = [], {}
    lines = (Path(a.reports) / f"{a.target}_missing.tsv").read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.strip():
            continue
        key, value, reason = (line.split("\t") + ["", ""])[:3]
        lemma = key.split(":", 1)[0]
        tag = f"{lemma}|{value}"
        if tag in done_keys:
            skipped["already added"] = skipped.get("already added", 0) + 1
            continue
        m = LINE.match(value)
        if not m or m.group(1) not in COMMON_POS or m.group(1) == "unknown" or m.group(2) not in levels:
            skipped["bad value"] = skipped.get("bad value", 0) + 1
            continue
        pos, cefr, gloss = m.groups()
        word = conn.execute("SELECT * FROM words WHERE lang=? AND lemma=?", (a.target, lemma)).fetchone()
        if word is None:
            skipped["word not found"] = skipped.get("word not found", 0) + 1
            continue
        senses = conn.execute("SELECT sense_key, pos, gloss, commonness FROM senses WHERE word_id=?",
                              (word["word_id"],)).fetchall()
        if any(s["pos"] == pos and similar(s["gloss"] or "", gloss) for s in senses) or \
                any(x[0] == word["word_id"] and x[1] == pos and similar(x[2], gloss) for x in added):
            skipped["same as an existing sense"] = skipped.get("same as an existing sense", 0) + 1
            continue
        taken = {s["sense_key"] for s in senses} | {x[3] for x in added if x[0] == word["word_id"]}
        sk = sense_key_for(gloss, taken)
        common = max([s["commonness"] or 0 for s in senses] + [x[4] for x in added if x[0] == word["word_id"]]
                     + [0]) + 1
        added.append((word["word_id"], pos, gloss, sk, common, cefr, word, tag, reason))
        if a.limit and len(added) >= a.limit:
            break
    print(f"{a.target}: eklenecek {len(added)}, atlanan {skipped}")
    for wid, pos, gloss, sk, common, cefr, word, tag, reason in added[:15]:
        print(f"  {word['lemma']}:{sk} ({pos}, {cefr}) {gloss}")
    if not a.yes:
        print("Kuru çalıştırma. Yazmak için --yes.")
        return 0
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with conn:
        for wid, pos, gloss, sk, common, cefr, word, tag, reason in added:
            sid = insert_approved_sense(conn, word, None, sk, pos, gloss, cefr, False, True, common)
            conn.execute("""INSERT INTO manual_fixes(source, fix_key, field, old_value, new_value, severity, reason,
                              status, problems, applied_at) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                         (SOURCE, tag, "add_sense", None, json.dumps({"sense_id": sid, "sense_key": sk}),
                          "error", reason, "applied", None, now))
    print(f"Yazıldı: {len(added)} anlam. Sonra: python -m wabeely --target {a.target} run")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
