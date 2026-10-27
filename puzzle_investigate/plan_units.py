"""Unit plan: puzzle -> matching -> puzzle ... per level, no AI.

Input (read-only):
  out_v2/puzzles_vocab_level3.db   puzzles from the latest rules
  ../build/pipeline.db             lemma pool (for words that cannot be in puzzles)

Rules (user, 2026-09-27):
  * Every target-level word of a level is seen at least 3 and at most 4 times
    in that level (puzzle grid appearances + matching appearances).
  * Puzzles and matchings alternate; words that never fit a puzzle are
    taught only through matchings.

Study assumptions:
  * Only the level's own (target) words count; borrowed neighbour words in a
    puzzle are extra practice and are not counted.
  * Bonus words do not count as an exposure.
  * A matching has 4–6 pairs (6 preferred). A word never appears twice in the
    same matching and, where possible, not in two units in a row.
  * Each matching mixes: up to 3 words from the puzzle just played (review),
    new words (first time seen), and older words that still need exposures.
  * If exposures are still missing after the last puzzle, extra matchings are
    added at the end of the level ("review block").
  * --long adds lemmas that can never be in a puzzle (8+ or 1–2 letters) to the
    level's words; they are taught by matching only.

Writes only to out_v3/.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import json
import math
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import generate_puzzles as v1  # noqa: E402
import generate_puzzles_v2 as v2  # noqa: E402
from wabeely.lang import load_language  # noqa: E402

LEVELS = ["A1", "A2", "B1", "B2"]
MIN_EXP, MAX_EXP = 3, 4
SIZE_MAX, SIZE_MIN = 6, 4
REVIEW_FROM_PUZZLE = 3
PUZZLE_DB = HERE / "out_v2" / "puzzles_vocab_level3.db"


def level_words(include_long: bool) -> dict[str, dict[str, str]]:
    """level -> {lemma: 'puzzle_pool' | 'matching_only'}"""
    lang = load_language("en", ROOT / "languages")
    pool = v1.load_pool(ROOT / "build" / "pipeline.db", "content", lang, 3, 7)
    block = v2.load_blocklist()
    out = {lv: {} for lv in LEVELS}
    for w, l in pool.items():
        if l.level in out and w not in block:
            out[l.level][w] = "puzzle_pool"
    if include_long:
        con = sqlite3.connect(f"file:{(ROOT / 'build' / 'pipeline.db').as_posix()}?mode=ro", uri=True)
        best = {}
        for lemma, pos, cefr in con.execute(
                "SELECT lemma, pos, source_cefr FROM lexemes WHERE lang='en' AND game_length_ok=0"):
            if pos in v1.FUNCTION_POS or cefr not in v1.POOL_LEVELS:
                continue
            lemma = lemma.lower()
            if lemma in block or lemma in pool:
                continue
            if lemma not in best or v1.POOL_LEVELS.index(cefr) < v1.POOL_LEVELS.index(best[lemma]):
                best[lemma] = cefr
        con.close()
        for w, lv in best.items():
            if lv in out:
                out[lv][w] = "matching_only"
    return out


def plan_level(level: str, words: dict[str, str], puzzles: list[list[str]]):
    """puzzles: target words of each puzzle, in play order. Returns (units, exposures)."""
    exp = Counter()
    mcount = Counter()   # matching appearances
    last = {}
    units = []
    # a word's puzzle appearances are fixed; the rest must come from matchings
    puzzle_uses = Counter(w for p in puzzles for w in p)
    need = {w: max(0, MIN_EXP - puzzle_uses[w]) for w in words}
    total_need = sum(need.values())
    M = math.ceil(total_need / SIZE_MAX)
    P = len(puzzles)
    # words never in a puzzle, introduced in a fixed pseudo-random order (spreads long words out)
    new_words = sorted((w for w in words if puzzle_uses[w] == 0), key=hash_key)
    new_idx = 0
    remaining_need = dict(need)

    def matching(after_puzzle: list[str] | None, n_left: int, tail: bool = False):
        nonlocal new_idx
        u = len(units)
        chosen: list[str] = []
        kinds: Counter = Counter()

        def ok(w, gap=True):
            return (w not in chosen and mcount[w] + puzzle_uses[w] < MAX_EXP and
                    (not gap or u - last.get(w, -99) >= 2))

        # 1. review from the puzzle just played
        if after_puzzle:
            for w in sorted(after_puzzle, key=lambda w: (-remaining_need[w], w)):
                if len(chosen) >= REVIEW_FROM_PUZZLE:
                    break
                if remaining_need[w] > 0 and ok(w, gap=False):
                    chosen.append(w); kinds["review_puzzle"] += 1
        # 2. new words, at the pace needed to introduce all of them in time
        left_new = len(new_words) - new_idx
        quota = math.ceil(left_new / max(n_left, 1)) if left_new else 0
        while quota > 0 and new_idx < len(new_words) and len(chosen) < SIZE_MAX:
            w = new_words[new_idx]; new_idx += 1
            chosen.append(w); kinds["new"] += 1; quota -= 1
        # 3. spaced review: words that still need exposures, longest-waiting first
        pending = sorted((w for w, n in remaining_need.items() if n > 0 and w in last),
                         key=lambda w: (last[w], w))
        for gap in (True, False):
            for w in pending:
                if len(chosen) >= SIZE_MAX:
                    break
                if ok(w, gap):
                    chosen.append(w); kinds["review_spaced"] += 1
        # 4. top up to the minimum size with words that may still take one more exposure
        if len(chosen) < SIZE_MIN:
            filler = sorted((w for w in words if exp[w] > 0 and mcount[w] + puzzle_uses[w] < MAX_EXP
                             and w not in chosen),
                            key=lambda w: (exp[w], last.get(w, -99), w))
            for w in filler:
                if len(chosen) >= SIZE_MIN:
                    break
                chosen.append(w); kinds["filler"] += 1
        if not chosen:
            return False
        for w in chosen:
            exp[w] += 1
            mcount[w] += 1
            last[w] = u
            remaining_need[w] = max(0, remaining_need[w] - 1)
        units.append({"kind": "match", "words": chosen, "size": len(chosen), "mix": dict(kinds),
                      "after_last_puzzle": tail})
        return True

    # interleave: after puzzle i, k_i matchings so that M are spread over P puzzles
    for i, p in enumerate(puzzles):
        u = len(units)
        for w in p:
            exp[w] += 1
            last[w] = u
        units.append({"kind": "puzzle", "words": p, "size": len(p)})
        k = (i + 1) * M // P - i * M // P
        for j in range(k):
            n_left = M - sum(1 for x in units if x["kind"] == "match")
            matching(p if j == 0 else None, n_left)
    # review block: whatever is still missing
    guard = 0
    while (any(n > 0 for n in remaining_need.values()) or new_idx < len(new_words)) and guard < 10000:
        guard += 1
        if not matching(None, 1, tail=True):
            break
    return units, exp


def _runs(units):
    """For each puzzle, the list of matchings that follow it (before the next puzzle)."""
    out, cur = [], None
    for u in units:
        if u["kind"] == "puzzle":
            if cur is not None:
                out.append(cur)
            cur = []
        elif cur is not None and not u["after_last_puzzle"]:
            cur.append(u)
    if cur is not None:
        out.append(cur)
    return out


def hash_key(w: str) -> str:
    import hashlib
    return hashlib.sha256(f"42:{w}".encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--long", action="store_true", help="also teach 8+ / 1–2 letter lemmas via matching")
    a = ap.parse_args()
    tag = "with_long" if a.long else "puzzle_pool"
    out = HERE / "out_v3"
    out.mkdir(exist_ok=True)
    con = sqlite3.connect(f"file:{PUZZLE_DB.as_posix()}?mode=ro", uri=True)
    lw = level_words(a.long)
    stats = {"tag": tag, "rules": {"min_exposures": MIN_EXP, "max_exposures": MAX_EXP,
                                   "matching_size": [SIZE_MIN, SIZE_MAX]}, "levels": {}}
    rows = []
    for level in LEVELS:
        words = lw[level]
        puzzles = []
        for (pid,) in con.execute("SELECT puzzle_id FROM puzzles WHERE cefr=? ORDER BY puzzle_id", (level,)):
            ws = [r[0].lower() for r in con.execute(
                "SELECT answer FROM puzzle_words WHERE puzzle_id=? AND level_role='target'", (pid,))]
            puzzles.append([w for w in ws if w in words])
        units, exp = plan_level(level, words, puzzles)
        matches = [u for u in units if u["kind"] == "match"]
        seen_puzzle = {w for p in puzzles for w in p}
        by_exp = Counter(exp[w] for w in words)
        bad = [w for w in words if not (MIN_EXP <= exp[w] <= MAX_EXP)]
        stats["levels"][level] = {
            "words_total": len(words),
            "words_in_puzzles": len(seen_puzzle),
            "words_matching_only": len(words) - len(seen_puzzle),
            "of_which_long_or_short": sum(1 for w, k in words.items() if k == "matching_only"),
            "puzzles": len(puzzles),
            "matchings": len(matches),
            "matchings_in_review_block": sum(1 for m in matches if m["after_last_puzzle"]),
            "matching_sizes": dict(sorted(Counter(m["size"] for m in matches).items(), reverse=True)),
            "units_total": len(units),
            "matchings_after_each_puzzle": dict(sorted(Counter(
                sum(1 for _ in grp) for grp in _runs(units)).items())),
            "exposure_histogram": dict(sorted(by_exp.items())),
            "rule_violations": len(bad),
            "violations_sample": bad[:20],
            "matching_slots": sum(m["size"] for m in matches),
            "mix_totals": dict(sum((Counter(m["mix"]) for m in matches), Counter())),
        }
        for i, u in enumerate(units):
            rows.append((level, i + 1, u["kind"], u["size"], " ".join(u["words"])))
        S = stats["levels"][level]
        print(f"[{tag}] {level}: words {S['words_total']} | puzzles {S['puzzles']} | matchings "
              f"{S['matchings']} sizes {S['matching_sizes']} | review block {S['matchings_in_review_block']} | "
              f"per puzzle {S['matchings_after_each_puzzle']} | "
              f"exposures {S['exposure_histogram']} | violations {S['rule_violations']}")
    con.close()
    (out / f"units_{tag}.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(out / f"units_{tag}.csv", "w", encoding="utf-8") as f:
        f.write("level,seq,kind,size,words\n")
        for r in rows:
            f.write(",".join(map(str, r)) + "\n")


if __name__ == "__main__":
    main()
