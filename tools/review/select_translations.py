"""Selective translation review (decision 71): which senses of a target get their <native> translation reviewed.

Picks, from content.db, every sense of TARGET whose primary NATIVE translation
  * was not an agreement of the two models (arbiter or cross-check decided it, from the pipeline DB),
  * or fails a deterministic check (alphabet, length, and for German natives: article, noun capital, verb infinitive),
plus a seeded random sample of the agreed rest. Senses listed in --exclude (entries.json files of batches already
reviewed) are left out. Writes a key list for build_cloud_batches.py --keys and prints the counts.

    python tools/review/select_translations.py en de review_work_en_de/keys.txt --sample 750 \
        --exclude review_work_de_cloud/review_inbox/de/trans_en_de/entries.json:batch_001-batch_004
"""
import argparse
import json
import random
import sqlite3
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from wabeely.checks import check_translation  # noqa: E402
from wabeely.config import load_config  # noqa: E402
from wabeely.lang import load_language  # noqa: E402

ARTICLES = ("der ", "die ", "das ", "ein ", "eine ")


def det_problems(text: str, pos: str, native: str, prof) -> list[str]:
    out = check_translation(text, max_words=4, lang=prof)
    if native == "de":
        t = text.strip()
        if t.lower().startswith(ARTICLES):
            out.append("article")
        if pos == "noun" and t[:1].islower():
            out.append("noun not capitalised")
        if pos == "verb" and not t.split()[-1].endswith("n"):
            out.append("verb not an infinitive")
    return out


def excluded_keys(spec: str) -> set[str]:
    """path/entries.json:batch_001-batch_004 → the keys of those batches (from the batch files next to it)."""
    path, _, rng = spec.partition(":")
    folder = Path(path).parent
    lo, _, hi = rng.partition("-")
    keys = set()
    for b in sorted((folder / "batches").glob("batch_*.txt")):
        if lo <= b.stem <= (hi or lo):
            for line in b.read_text(encoding="utf-8").splitlines():
                if line.startswith("[") and "]" in line:
                    keys.add(line[1:line.index("]")])
    return keys


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("native")
    ap.add_argument("out")
    ap.add_argument("--db", default="dist/content.db")
    ap.add_argument("--sample", type=int, default=750)
    ap.add_argument("--seed", type=int, default=71)
    ap.add_argument("--exclude", action="append", default=[])
    a = ap.parse_args()
    cfg = load_config(ROOT / "config.yaml", root=ROOT, target=a.target)
    prof = load_language(a.native)
    pipe = sqlite3.connect(f"file:{cfg.path('pipeline_db').as_posix()}?mode=ro", uri=True)
    how = {f"{lemma}:{key}": by for lemma, key, by in pipe.execute(
        """SELECT w.lemma, s.sense_key, t.decided_by FROM translations t JOIN senses s USING(sense_id)
           JOIN words w ON w.word_id = s.word_id WHERE t.lang = ? AND t.is_primary = 1""", (a.native,))}
    con = sqlite3.connect(f"file:{(ROOT / a.db).as_posix()}?mode=ro", uri=True)
    rows = con.execute(
        """SELECT w.lemma, s.sense_key, s.pos, t.rank, t.text FROM senses s JOIN words w USING(word_id)
           JOIN translations t ON t.sense_id = s.sense_id AND t.native_lang = ?
           WHERE w.lang = ? AND s.status = 'active' ORDER BY w.lemma, s.sense_key, t.rank""",
        (a.native, a.target)).fetchall()
    skip = set().union(*(excluded_keys(x) for x in a.exclude)) if a.exclude else set()
    reason: dict[str, str] = {}
    agreed: list[str] = []
    st: Counter = Counter()
    seen = set()
    for lemma, key, pos, rank, text in rows:
        k = f"{lemma}:{key}"
        if k in skip:
            st["excluded_reviewed"] += 1 if k not in seen else 0
            seen.add(k)
            continue
        probs = det_problems(text, pos, a.native, prof)
        if probs:
            reason[k] = "check: " + ", ".join(probs)
        if k in seen:
            continue
        seen.add(k)
        by = how.get(k, "unknown")
        st[f"decided_by_{by}"] += 1
        if by != "agreement":
            reason.setdefault(k, by)
        else:
            agreed.append(k)
    for k, r in reason.items():
        st["selected_check" if r.startswith("check") else "selected_disagreement"] += 1
    rest = sorted(k for k in agreed if k not in reason)
    sample = random.Random(a.seed).sample(rest, min(a.sample, len(rest)))
    st["selected_sample"] = len(sample)
    for k in sample:
        reason[k] = "sample"
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(f"{k}\t{reason[k]}\n" for k in sorted(reason)), encoding="utf-8")
    print(f"{a.target}→{a.native}: {len(reason)} selected → {out}  {dict(st)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
