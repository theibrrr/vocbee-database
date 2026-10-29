"""Decision 98: words for the dictionary review pilot (prompts/dictionary_review.v1.md). Free, read-only.

    python tools/review/select_dictionary_pilot.py review_work_dict_pilot --senses 40

Per target: the seed words (known errors, to measure how many the reviewers find), then random words until --senses
senses; a word always goes with all its active senses (so a missing sense can be seen). The worked-example words of
the prompt are left out. Writes <out>/<target>/keys.txt (lemma:sense_key + tab + seed/random) and prints the
build_cloud_batches.py commands.
"""
from __future__ import annotations

import argparse
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANGS = ["en", "tr", "de", "es", "fr"]
DB = ROOT / "dist" / "content.db"   # what the app has; build_cloud_batches.py reads it too
# known errors found on 2026-10-29 (native pilot v4 "source" flags and the user's uno example)
SEEDS = {"es": ["uno", "escritorio", "meta"], "tr": ["kazazede", "muhacir", "radyum"], "fr": ["protestation", "porte"],
         "en": [], "de": []}
EXCLUDE = {"de": {"Gift"}, "en": {"bank"}, "es": {"lunes", "rápidamente"}}   # the prompt's worked examples


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--senses", type=int, default=40)
    ap.add_argument("--seed", type=int, default=98)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    out = Path(a.out)
    for t in LANGS:
        c = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
        words: dict[str, list[str]] = {}
        for lemma, key in c.execute("SELECT w.lemma, s.sense_key FROM senses s JOIN words w USING(word_id) "
                                    "WHERE s.status='active' AND w.lang=? ORDER BY w.lemma, s.commonness", (t,)):
            words.setdefault(lemma, []).append(f"{lemma}:{key}")
        c.close()
        chosen = [(w, "seed") for w in SEEDS[t] if w in words]
        pool = sorted(w for w in words if w not in EXCLUDE.get(t, set()) and w not in SEEDS[t])
        rnd.shuffle(pool)
        n = sum(len(words[w]) for w, _ in chosen)
        for w in pool:
            if n >= a.senses:
                break
            if n + len(words[w]) > a.senses + 5:   # a word with many senses would crowd out the others
                continue
            chosen.append((w, "random"))
            n += len(words[w])
        d = out / t
        d.mkdir(parents=True, exist_ok=True)
        (d / "keys.txt").write_text("".join(f"{k}\t{why}\n" for w, why in chosen for k in words[w]), encoding="utf-8")
        natives = ",".join(x for x in LANGS if x != t)
        print(f"{t}: {len(chosen)} kelime, {n} anlam (tohum: {', '.join(w for w, why in chosen if why == 'seed') or '-'})")
        print(f"  python tools/review/build_cloud_batches.py dist/content.db {d.as_posix()} --lang {t} "
              f"--natives {natives} --keys {(d / 'keys.txt').as_posix()} --size 25")


if __name__ == "__main__":
    main()
