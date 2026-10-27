"""Puzzle feasibility study v2 (A1–B2), no AI.

Rule changes vs v1 (user decision, 2026-09-27):
  * Level mix is a LEVEL-WIDE budget, not a per-puzzle rule: across all
    puzzles of level L, words from the neighbouring levels (L-1, L+1) may be at
    most 25% of the level's grid words (counted as grid slots). There is no
    per-puzzle 75% rule and no per-puzzle "max 1 upper word" rule any more.
    Only neighbouring levels are allowed, and every puzzle keeps at least one
    target-level word.
  * A word may appear as a grid word in at most 3 puzzles in total (all levels).
    Bonus words do not count.

Study assumptions (not in the brief):
  * Levels are built A1 -> B2. A word from the NEXT level (upper neighbour) may
    be borrowed at most once, so it keeps 2 of its 3 uses for its own level.
    A word from the PREVIOUS level (lower) may use whatever it has left.
  * Two passes per level. Pass 1 is a greedy set cover: it always builds the
    wheel that can still teach the most not-yet-seen target words, and only
    accepts a puzzle that teaches at least one. Pass 2 adds practice puzzles
    from whatever capacity is left (scarcest wheels first).
  * blocklist_en.txt is applied to grid and bonus words.

Reuses the v1 grid engine. Reads ../build/pipeline.db READ-ONLY and writes
only to out_v2/. Deterministic.

    python puzzle_investigate/generate_puzzles_v2.py            # main result
    python puzzle_investigate/generate_puzzles_v2.py --study    # all variants
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import heapq
import json
import random
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import generate_puzzles as v1  # noqa: E402
from generate_puzzles import (  # noqa: E402
    ACROSS, DOWN, MAX_WORDS, MIN_WORDS_RELAXED, MIN_WORDS_STRICT, POOL_LEVELS, PUZZLE_LEVELS, ROOT,
    Grid, build_anagram_index, load_pool, quality, roles_for, signature, spellable, write_samples,
)

import yaml  # noqa: E402

from wabeely.lang import load_language  # noqa: E402
from wabeely.puzzle import BonusWord, Puzzle, PuzzleWord, SenseInfo, ValidationContext, validate_puzzle  # noqa: E402

MAX_USES = 3              # a word appears in at most this many puzzles (grid only)
NEIGHBOR_SHARE = 0.25     # level-wide cap on neighbour-level grid slots
UPPER_BORROW = 1          # uses a not-yet-built level lends to the level below
ATTEMPTS = 30
GOOD_QUALITY = v1.GOOD_QUALITY


def load_blocklist() -> set[str]:
    p = HERE / "blocklist_en.txt"
    return {l.strip().lower() for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")}


class Budget:
    """Level-wide neighbour budget shared by every puzzle of one level.

    mode "slots": neighbour-level grid slots <= 25% of all grid slots of the level.
    mode "pool":  the level may borrow up to 25% of each neighbouring level's
                  lemmas (distinct words); no ratio on slots.
    mode "vocab" / "vocab_pre" (user's rule, 2026-09-27): the level's vocabulary
                  is 75% own words + 25% borrowed, i.e. at most n_targets/3
                  distinct words from both neighbours together (A2 with 750
                  words may borrow 250 -> 1000 words). No ratio on slots.
                  vocab_pre picks those words up front (most useful first).
    """

    def __init__(self, mode: str, level_of: dict, neighbor_pool_sizes: dict, n_targets: int = 0):
        self.mode = mode
        share = int(mode.rsplit("_s", 1)[1]) / 100 if "_s" in mode else NEIGHBOR_SHARE  # e.g. vocab_s40
        self.total_limit = int(n_targets * share / (1 - share))
        self.level_of = level_of
        self.target_slots = 0
        self.neighbor_slots = 0
        self.limit = {lv: int(n * NEIGHBOR_SHARE) for lv, n in neighbor_pool_sizes.items()}
        self.borrowed: dict[str, set] = defaultdict(set)

    def allow(self, word: str, t_now: int, pending_nb: list[str]) -> bool:
        if self.mode == "slots":
            # final N/(T+N) <= 25%  <=>  N <= T/3 ; checked as we go, T only grows
            n = self.neighbor_slots + len(pending_nb) + 1
            return n <= (self.target_slots + t_now) * NEIGHBOR_SHARE / (1 - NEIGHBOR_SHARE) + 1e-9
        if self.mode.startswith("vocab"):
            have = set().union(*self.borrowed.values()) if self.borrowed else set()
            if word in have:
                return True
            new = {w for w in pending_nb if w not in have}
            return len(have) + len(new) + 1 <= self.total_limit
        lv = self.level_of[word]
        if word in self.borrowed[lv]:
            return True
        new = {w for w in pending_nb if self.level_of[w] == lv and w not in self.borrowed[lv]}
        return len(self.borrowed[lv]) + len(new) + 1 <= self.limit[lv]

    def commit(self, word: str, role: str):
        if role == "target":
            self.target_slots += 1
        else:
            self.neighbor_slots += 1
            self.borrowed[self.level_of[word]].add(word)


def build_one(seed_word, cands, role_of, max_words, rng, usage, budget, min_target_share):
    g = Grid()
    g.place(seed_word, 0, 0, ACROSS if rng.random() < 0.7 else DOWN)
    placed = {seed_word: role_of[seed_word]}
    counts = Counter({role_of[seed_word]: 1})
    if role_of[seed_word] != "target" and not budget.allow(seed_word, 0, []):
        return g, placed, False
    by_role = defaultdict(list)
    for w in cands:
        if w != seed_word:
            by_role["target" if role_of[w] == "target" else "neighbor"].append(w)
    for lst in by_role.values():
        rng.shuffle(lst)  # unused words first, then longer ones
        lst.sort(key=lambda w: 3.0 * usage[w] - len(w) + rng.random() * 2.5)
    for _pass in range(2):
        for w in by_role["target"] + by_role["neighbor"]:
            if len(g.words) >= max_words or w in placed:
                continue
            is_t = role_of[w] == "target"
            if not is_t and not budget.allow(w, counts["target"],
                                             [x for x, r in placed.items() if r != "target"]):
                continue
            pos = g.best_position(w, rng)
            if pos is None:
                continue
            g.place(w, *pos)
            placed[w] = role_of[w]
            counts[role_of[w]] += 1
    if min_target_share >= 1:   # absolute minimum number of target words
        ok = counts["target"] >= min_target_share
    else:
        ok = counts["target"] >= 1 and counts["target"] >= min_target_share * len(g.words) - 1e-9
    return g, placed, ok


def run(tag: str, scenario: str, min_words: dict, min_target_share: float, cfg: dict, out_dir: Path,
        max_uses: int = MAX_USES, cap_scope: str = "global", mix_mode: str = "pool") -> dict:
    lang = load_language(cfg["languages"]["target"], ROOT / "languages")
    lim = cfg["limits"]
    min_len, max_len = lim["word_min_len"], lim["word_max_len"]
    seed = int(cfg["puzzle"]["random_seed"])
    block = load_blocklist()

    pool = load_pool(ROOT / "build" / "pipeline.db", scenario, lang, min_len, max_len)
    blocked_in_pool = sorted(w for w in pool if w in block)
    for w in blocked_in_pool:
        del pool[w]
    idx = build_anagram_index(pool)
    level_of = {w: l.level for w, l in pool.items()}

    senses = {l.lexeme_id: SenseInfo(l.lexeme_id, l.lexeme_id, w, l.level) for w, l in pool.items()}
    vpool = {w: l.lexeme_id for w, l in pool.items()}
    # per-puzzle mix checks switched off (rule is level-wide now); role/neighbour checks stay on
    vctx = ValidationContext(lang=lang, min_len=min_len, max_len=max_len, levels=POOL_LEVELS,
                             level_mix={"target": 0.0, "neighbor": 1.0, "max_upper_words": 99},
                             senses=senses, pool=vpool, require_complete_bonus=True)

    usage = Counter()            # grid uses over all levels
    borrowed_up = Counter()      # uses as an 'upper' word before the word's own level was built
    puzzles, all_failures = [], []
    stats = {"tag": tag, "scenario": scenario, "min_words": min_words, "max_words": MAX_WORDS,
             "min_target_share_per_puzzle": min_target_share, "max_uses": max_uses, "cap_scope": cap_scope, "mix_mode": mix_mode,
             "neighbor_share": NEIGHBOR_SHARE, "blocked_in_pool": blocked_in_pool,
             "pool_size": {lv: sum(1 for l in pool.values() if l.level == lv) for lv in POOL_LEVELS},
             "levels": {}}

    for level in PUZZLE_LEVELS:
        t0 = time.time()
        roles = roles_for(level)
        role_of_all = {w: roles[lv] for w, lv in level_of.items() if lv in roles}
        targets = sorted(w for w, r in role_of_all.items() if r == "target")
        wheel_sigs = sorted({signature(w) for w in role_of_all if len(w) >= min_len})
        cand_cache = {s: [w for w in spellable(s, idx, min_len) if w in role_of_all] for s in wheel_sigs}
        # scarcest wheels first; deterministic tie-break
        rnd = random.Random(f"{seed}:v2:order:{level}")
        tie = {s: rnd.random() for s in wheel_sigs}
        order = sorted(wheel_sigs, key=lambda s: (len(cand_cache[s]), tie[s]))
        n_targets = sum(1 for r in role_of_all.values() if r == "target")
        preselected = None
        if mix_mode == "vocab_pre":
            # usefulness of a neighbour word = number of target-word wheels it can be spelled from
            util = Counter()
            for t in role_of_all:
                if role_of_all[t] == "target" and len(t) >= 4:
                    for w in spellable(signature(t), idx, min_len):
                        if w in role_of_all and role_of_all[w] != "target":
                            util[w] += 1
            limit = int(n_targets * NEIGHBOR_SHARE / (1 - NEIGHBOR_SHARE))
            ranked = sorted(util, key=lambda w: (-util[w], len(w), w))
            preselected = set(ranked[:limit])
            role_of_all = {w: r for w, r in role_of_all.items() if r == "target" or w in preselected}
            cand_cache = {k: [w for w in v if w in role_of_all] for k, v in cand_cache.items()}
        budget = Budget(mix_mode, level_of, {lv: stats["pool_size"][lv] for lv, r in roles.items() if r != "target"},
                        n_targets)
        used_wheels: set[str] = set()
        level_puzzles = []
        fails = Counter()
        pass_counts = Counter()

        if cap_scope == "level":   # each level has its own 3 uses per word
            usage.clear()
            borrowed_up.clear()

        def available(w):
            if usage[w] >= max_uses:
                return False
            if cap_scope == "global" and role_of_all[w] == "upper" and borrowed_up[w] >= UPPER_BORROW:
                return False
            return True

        def try_wheel(s, pass_no):
            """Build and commit the best puzzle for wheel `s`; return True if one was committed."""
            size = len(s)
            mn, mx = min_words[size], MAX_WORDS[size]
            cands = [w for w in cand_cache[s] if available(w)]
            if len(cands) < mn:
                fails[f"p{pass_no}:too_few_words"] += 1
                return False
            if not any(role_of_all[w] == "target" for w in cands):
                fails[f"p{pass_no}:no_target_word"] += 1
                return False
            longest = [w for w in cands if len(w) == size]
            if not longest:
                fails[f"p{pass_no}:longest_word_used_up"] += 1
                return False
            new_targets = {w for w in cands if role_of_all[w] == "target" and usage[w] == 0}
            if pass_no == 1 and not new_targets:
                return False
            tl = [w for w in longest if role_of_all[w] == "target"]
            rng = random.Random(f"{seed}:v2:{tag}:{level}:{s}:{pass_no}")
            best = None
            for _ in range(ATTEMPTS):
                seed_word = rng.choice(sorted(tl or longest))
                g, placed, ok = build_one(seed_word, cands, role_of_all, mx, rng, usage, budget,
                                          min_target_share)
                if not ok or len(g.words) < mn:
                    continue
                new_n = len(set(placed) & new_targets)
                if pass_no == 1 and not new_n:
                    continue
                q, geo = quality(g, mx)
                key = (new_n if pass_no == 1 else 0, q, len(g.words))
                if best is None or key > best[0]:
                    best = (key, g, placed, geo, q)
            if best is None:
                fails[f"p{pass_no}:no_valid_layout"] += 1
                return False
            _, g, placed, geo, q = best
            r0, _, c0, _ = g.bbox()
            words = [PuzzleWord(w.upper(), r - r0, c - c0, d, sense_id=pool[w].lexeme_id,
                                level_role=placed[w], cefr=level_of[w]) for w, r, c, d in g.words]
            grid_set = set(placed)
            bonus = [BonusWord(b.upper(), pool[b].lexeme_id)
                     for b in spellable(s, idx, min_len) if b not in grid_set]
            p = Puzzle(target_lang=lang.code, cefr=level, wheel=s.upper(), rows=geo["rows"],
                       cols=geo["cols"], words=words, bonus_words=bonus, quality=q)
            issues = validate_puzzle(p, vctx)
            if issues:
                fails[f"p{pass_no}:validator_rejected"] += 1
                all_failures.append((level, s, ";".join(i.code for i in issues)))
                return False
            used_wheels.add(s)
            level_puzzles.append((p, geo))
            pass_counts[pass_no] += 1
            for w, role in placed.items():
                usage[w] += 1
                if role == "upper":
                    borrowed_up[w] += 1
                budget.commit(w, role)
            return True

        def new_score(s):
            return sum(1 for w in cand_cache[s]
                       if role_of_all[w] == "target" and usage[w] == 0 and available(w))

        # pass 1: lazy greedy set cover -- always build the wheel that can teach the most new words
        heap = [(-new_score(s), len(cand_cache[s]), tie[s], s) for s in wheel_sigs]
        heapq.heapify(heap)
        while heap:
            neg, nc, tb, s = heapq.heappop(heap)
            cur = new_score(s)
            if cur == 0:
                continue
            if heap and cur < -heap[0][0]:
                heapq.heappush(heap, (-cur, nc, tb, s))  # stale score, re-queue
                continue
            try_wheel(s, 1)  # success or failure, this wheel is not retried in pass 1
        # pass 2: practice puzzles from remaining capacity, scarcest wheels first
        for s in order:
            if s not in used_wheels:
                try_wheel(s, 2)

        puzzles.extend(level_puzzles)
        # ---- level stats + level-wide rule checks
        slots = Counter(w.level_role for p, _ in level_puzzles for w in p.words)
        tot = sum(slots.values())
        nb_share = (slots["lower"] + slots["upper"]) / tot if tot else 0.0
        distinct = defaultdict(set)
        for p, _ in level_puzzles:
            for w in p.words:
                distinct[w.level_role].add(w.answer.lower())
        n_distinct = sum(len(v) for v in distinct.values())
        covered = [w for w in targets if w in distinct["target"]]
        qs = [p.quality for p, _ in level_puzzles]
        stats["levels"][level] = {
            "target_lemmas": len(targets),
            "wheels_tried": len(order),
            "puzzles": len(level_puzzles),
            "puzzles_pass1_new_words": pass_counts[1],
            "puzzles_pass2_practice": pass_counts[2],
            "weak_puzzles": sum(q < GOOD_QUALITY for q in qs),
            "grid_slots": dict(slots),
            "neighbor_slot_share_pct": round(100 * nb_share, 1),
            "distinct_words": {k: len(v) for k, v in distinct.items()},
            "neighbor_distinct_share_pct": round(100 * (n_distinct - len(distinct["target"])) / max(n_distinct, 1), 1),
            "borrowed_distinct": {lv: len(ws) for lv, ws in budget.borrowed.items()},
            "borrow_limit": {"total": budget.total_limit} if mix_mode.startswith("vocab") else budget.limit,
            "level_vocabulary": len(targets) + sum(len(v) for v in budget.borrowed.values()),
            "preselected_neighbors": len(preselected) if preselected is not None else None,
            "level_rule_ok": (nb_share <= NEIGHBOR_SHARE + 1e-9) if mix_mode == "slots" else
                             (sum(len(v) for v in budget.borrowed.values()) <= budget.total_limit)
                             if mix_mode.startswith("vocab") else
                             all(len(budget.borrowed[lv]) <= budget.limit[lv] for lv in budget.limit),
            "target_coverage": len(covered),
            "target_coverage_pct": round(100 * len(covered) / max(len(targets), 1), 1),
            "uncovered_sample": [w for w in targets if w not in distinct["target"]][:40],
            "by_wheel_size": dict(sorted(Counter(len(p.wheel) for p, _ in level_puzzles).items())),
            "words_per_puzzle": dict(sorted(Counter(len(p.words) for p, _ in level_puzzles).items())),
            "targets_per_puzzle": dict(sorted(Counter(sum(w.level_role == "target" for w in p.words)
                                                      for p, _ in level_puzzles).items())),
            "quality_mean": round(sum(qs) / len(qs), 3) if qs else None,
            "quality_quartiles": [round(sorted(qs)[int(len(qs) * f)], 3) for f in (0.25, 0.5, 0.75)] if qs else None,
            "bonus_mean": round(sum(len(p.bonus_words) for p, _ in level_puzzles) / max(len(level_puzzles), 1), 2),
            "grid_mean": [round(sum(g["rows"] for _, g in level_puzzles) / max(len(level_puzzles), 1), 2),
                          round(sum(g["cols"] for _, g in level_puzzles) / max(len(level_puzzles), 1), 2)],
            "fail_counts": dict(fails),
            "seconds": round(time.time() - t0, 1),
        }
        L = stats["levels"][level]
        print(f"[{tag}] {level}: {L['puzzles']} puzzles (new {L['puzzles_pass1_new_words']}, "
              f"practice {L['puzzles_pass2_practice']}, weak {L['weak_puzzles']}), coverage "
              f"{L['target_coverage_pct']}%, neighbour slots {L['neighbor_slot_share_pct']}%", flush=True)

    # ---- global checks
    grid_use = Counter(w.answer.lower() for p, _ in puzzles for w in p.words)
    lvl_use = Counter((p.cefr, w.answer.lower()) for p, _ in puzzles for w in p.words)
    stats["max_uses_observed"] = max(grid_use.values()) if grid_use else 0
    stats["max_uses_observed_per_level"] = max(lvl_use.values()) if lvl_use else 0
    stats["use_histogram"] = dict(sorted(Counter(grid_use.values()).items()))
    stats["validator_rejected"] = len(all_failures)
    stats["total_puzzles"] = len(puzzles)
    assert (stats["max_uses_observed"] if cap_scope == "global" else stats["max_uses_observed_per_level"]) <= max_uses
    assert all(v["level_rule_ok"] for v in stats["levels"].values())

    v1.write_db(out_dir / f"puzzles_{tag}.db", puzzles, pool)
    write_samples(out_dir / f"samples_{tag}.txt", puzzles)
    (out_dir / f"stats_{tag}.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    return stats


NO_CAP = 10**6
VARIANTS = {
    # tag: (scenario, min_words, min target share (<1) or count (>=1) per puzzle, max uses, cap scope, mix)
    # --- user's rules, 2026-09-27 (second round): 3 uses per level, vocabulary 75% own + 25% borrowed
    "vocab_level3": ("content", MIN_WORDS_STRICT, 0.0, 3, "level", "vocab"),
    "vocab_pre_level3": ("content", MIN_WORDS_STRICT, 0.0, 3, "level", "vocab_pre"),
    "vocab_pre_level3_min2": ("content", MIN_WORDS_STRICT, 2, 3, "level", "vocab_pre"),
    "vocab_pre_nocap": ("content", MIN_WORDS_STRICT, 0.0, NO_CAP, "level", "vocab_pre"),
    # sensitivity: 60% own + 40% borrowed / 50% + 50%
    "vocab40_level3": ("content", MIN_WORDS_STRICT, 0.0, 3, "level", "vocab_s40"),
    "vocab50_level3": ("content", MIN_WORDS_STRICT, 0.0, 3, "level", "vocab_s50"),
    # --- earlier readings, kept for comparison
    "pool_cap3": ("content", MIN_WORDS_STRICT, 0.0, 3, "global", "pool"),
    "pool_cap3_level": ("content", MIN_WORDS_STRICT, 0.0, 3, "level", "pool"),
    "pool_cap3_relaxed": ("content", MIN_WORDS_RELAXED, 0.0, 3, "global", "pool"),
    "pool_cap5": ("content", MIN_WORDS_STRICT, 0.0, 5, "global", "pool"),
    "pool_nocap": ("content", MIN_WORDS_STRICT, 0.0, NO_CAP, "global", "pool"),
    "slots_cap3": ("content", MIN_WORDS_STRICT, 0.0, 3, "global", "slots"),
    "slots_nocap": ("content", MIN_WORDS_STRICT, 0.0, NO_CAP, "global", "slots"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", action="store_true", help="run every variant")
    ap.add_argument("--round3", action="store_true", help="run only the vocab_* variants (latest rules)")
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="vocab_level3")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    out = HERE / "out_v2"
    out.mkdir(exist_ok=True)
    ap_only = [t for t in VARIANTS if t.startswith("vocab")] if a.round3 else None
    for tag in (ap_only or (VARIANTS if a.study else [a.variant])):
        sc, mw, share, mu, scope, mix = VARIANTS[tag]
        run(tag, sc, mw, share, cfg, out, mu, scope, mix)


if __name__ == "__main__":
    main()
