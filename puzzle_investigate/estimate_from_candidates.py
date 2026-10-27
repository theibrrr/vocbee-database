"""Rough puzzle count per target language from the candidate lists (task 1), before any sense exists. API yok.

Each core candidate = one sense at its anchor level; game-eligible when its play_form fits the wheel.
Real numbers come after the sense stage (≈1.67 senses per word, some senses not game-eligible).
EN: the real content.db (A1–B2) + C1 candidates.

    python puzzle_investigate/estimate_from_candidates.py tr de es fr en
"""
from __future__ import annotations

import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from wabeely.config import load_config  # noqa: E402
from wabeely.lang import load_language  # noqa: E402
from wabeely.puzzle.generate import Rules, generate  # noqa: E402
from wabeely.puzzle.stage import blocklist_for  # noqa: E402

LEVELS = ["A1", "A2", "B1", "B2", "C1"]


def candidates(lang: str):
    with open(ROOT / "data" / "derived" / "candidates" / f"{lang}.tsv", encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        for r in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["tier"] == "core" and " " not in r["lemma"]:
                yield r


def build_db(lang: str) -> sqlite3.Connection:
    prof = load_language(lang)
    con = sqlite3.connect(":memory:")
    con.executescript("""CREATE TABLE words(word_id INTEGER PRIMARY KEY, lang TEXT, lemma TEXT, play_form TEXT);
        CREATE TABLE senses(sense_id INTEGER PRIMARY KEY, word_id INTEGER, cefr TEXT, pos TEXT, status TEXT,
                            game_eligible INTEGER, commonness REAL);""")
    wid = sid = 0
    if lang == "en":
        src = sqlite3.connect(f"file:{(ROOT / 'dist' / 'content.db').as_posix()}?mode=ro", uri=True)
        for row in src.execute("SELECT word_id, lang, lemma, play_form FROM words WHERE lang='en'"):
            con.execute("INSERT INTO words VALUES (?,?,?,?)", row)
        for row in src.execute("SELECT sense_id, word_id, cefr, pos, status, game_eligible, commonness FROM senses"):
            con.execute("INSERT INTO senses VALUES (?,?,?,?,?,?,?)", row)
        wid = con.execute("SELECT max(word_id) FROM words").fetchone()[0]
        sid = con.execute("SELECT max(sense_id) FROM senses").fetchone()[0]
    for r in candidates(lang):
        pos = [p for p in r["pos"].split(",") if p and p != "proper_noun"] or ["noun"]
        main = "verb" if "verb" in pos and lang == "tr" and r["lemma"].endswith(("mak", "mek")) else pos[0]
        pf = prof.play_form(r["lemma"], set(pos))
        wid += 1
        sid += 1
        con.execute("INSERT INTO words VALUES (?,?,?,?)", (wid, lang, r["lemma"], pf))
        con.execute("INSERT INTO senses VALUES (?,?,?,?,?,?,?)",
                    (sid, wid, r["anchor_cefr"], main, "active", int(pf is not None), 1.0))
    return con


def main() -> int:
    cfg = load_config()
    rules = Rules.from_config(cfg.raw.get("puzzle", {}))
    out = {}
    for lang in sys.argv[1:] or ["tr", "de", "es", "fr", "en"]:
        print(f"== {lang}", flush=True)
        con = build_db(lang)
        puzzles, stats = generate(con, lang, LEVELS, rules, blocklist_for(cfg, lang),
                                  log=lambda m: print(m, flush=True))
        out[lang] = {lv: stats[lv]["puzzles"] for lv in LEVELS}
        print(f"{lang}: {len(puzzles)} bulmaca {out[lang]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
