"""Puzzle feasibility study (A1–B2), no AI.

Question: with today's lemma pool and the brief's rules (3–7 letter wheel,
lemma-only, ~75% target level, only neighbouring levels, at most 1 upper-level
word) how many good puzzles can we build per CEFR level?

Stand-in for real senses: every lemma counts as ONE sense whose CEFR is the
lowest `source_cefr` over its POS entries (senses/content stages have only run
for 100 lexemes, so real sense CEFRs do not exist yet).

Reads ../build/pipeline.db READ-ONLY and imports the repo's validator. Writes
only inside this folder (out/). Deterministic: same seed -> same output.

    python puzzle_investigate/generate_puzzles.py            # recommended config
    python puzzle_investigate/generate_puzzles.py --study    # all 4 comparison configs
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # do not touch wabeely/__pycache__

import argparse
import json
import math
import random
import sqlite3
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import yaml  # noqa: E402

from wabeely.cefr import level_index  # noqa: E402
from wabeely.lang import load_language  # noqa: E402
from wabeely.puzzle import (  # noqa: E402
    BonusWord, Puzzle, PuzzleWord, SenseInfo, ValidationContext, validate_puzzle,
)

# ---------------------------------------------------------------- settings
PUZZLE_LEVELS = ["A1", "A2", "B1", "B2"]
POOL_LEVELS = ["A1", "A2", "B1", "B2", "C1"]          # C1 only as B2's upper neighbour + bonus
FUNCTION_POS = {"pronoun", "determiner", "conjunction", "preposition",
                "numeral", "interjection", "modal", "particle"}
# words per puzzle, by wheel size (study assumption, Word-of-Wonders-like)
MIN_WORDS_STRICT = {3: 3, 4: 3, 5: 4, 6: 5, 7: 5}
MIN_WORDS_RELAXED = {3: 3, 4: 3, 5: 3, 6: 4, 7: 4}   # sensitivity: one word fewer for 5–7 letter wheels
MIN_WORDS = MIN_WORDS_STRICT
MAX_WORDS = {3: 4, 4: 5, 5: 6, 6: 7, 7: 8}
ATTEMPTS = 40          # grid layouts tried per wheel; best one is kept
MAX_DIM = 10           # hard cap on grid rows/cols
GOOD_QUALITY = 0.65    # below this a puzzle is reported as "weak"
ACROSS, DOWN = "across", "down"
STEP = {ACROSS: (0, 1), DOWN: (1, 0)}


# ---------------------------------------------------------------- pool
@dataclass
class Lemma:
    lemma: str
    lexeme_id: int
    level: str
    pos: list[str]


def load_pool(db_path: Path, scenario: str, lang, min_len: int, max_len: int) -> dict[str, Lemma]:
    con = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    rows = con.execute(
        "SELECT lexeme_id, lemma, pos, source_cefr FROM lexemes "
        "WHERE lang = ? AND game_length_ok = 1 ORDER BY lexeme_id", (lang.code,)
    ).fetchall()
    con.close()
    by_lemma: dict[str, list[tuple]] = defaultdict(list)
    for lid, lemma, pos, cefr in rows:
        lemma = lang.lower(lemma)
        if cefr not in POOL_LEVELS or not lang.is_game_word(lemma, min_len, max_len):
            continue
        if scenario == "content" and pos in FUNCTION_POS:
            continue
        by_lemma[lemma].append((level_index(cefr), lid, pos, cefr))
    pool = {}
    for lemma, entries in by_lemma.items():
        entries.sort()
        _, lid, _, cefr = entries[0]
        pool[lemma] = Lemma(lemma, lid, cefr, sorted({e[2] for e in entries}))
    return pool


def signature(word: str) -> str:
    return "".join(sorted(word))


def build_anagram_index(pool: dict[str, Lemma]) -> dict[str, list[str]]:
    idx: dict[str, list[str]] = defaultdict(list)
    for w in pool:
        idx[signature(w)].append(w)
    return idx


def spellable(wheel_sig: str, idx: dict[str, list[str]], min_len: int) -> list[str]:
    """All pool lemmas whose letters are a sub-multiset of the wheel."""
    out: set[str] = set()
    letters = list(wheel_sig)
    for k in range(min_len, len(letters) + 1):
        for combo in set(combinations(letters, k)):
            out.update(idx.get("".join(combo), ()))
    return sorted(out)


# ---------------------------------------------------------------- grid engine
@dataclass
class Grid:
    cells: dict = field(default_factory=dict)      # (r,c) -> letter
    dirs: dict = field(default_factory=dict)       # (r,c) -> set(direction)
    words: list = field(default_factory=list)      # (word, r, c, dir)

    def bbox(self):
        rs = [r for r, _ in self.cells]
        cs = [c for _, c in self.cells]
        return min(rs), max(rs), min(cs), max(cs)

    def check(self, word, r, c, d):
        """Crossing count if `word` fits at (r,c,d), else -1."""
        dr, dc = STEP[d]
        if (r - dr, c - dc) in self.cells or (r + len(word) * dr, c + len(word) * dc) in self.cells:
            return -1
        crossings = 0
        for i, ch in enumerate(word):
            cell = (r + i * dr, c + i * dc)
            cur = self.cells.get(cell)
            if cur is not None:
                if cur != ch or d in self.dirs[cell]:
                    return -1
                crossings += 1
            else:
                if (cell[0] + dc, cell[1] + dr) in self.cells or (cell[0] - dc, cell[1] - dr) in self.cells:
                    return -1
        if self.words and crossings == 0:
            return -1
        if self.cells:
            r0, r1, c0, c1 = self.bbox()
            end_r, end_c = r + (len(word) - 1) * dr, c + (len(word) - 1) * dc
            if max(r1, end_r) - min(r0, r) + 1 > MAX_DIM or max(c1, end_c) - min(c0, c) + 1 > MAX_DIM:
                return -1
        return crossings

    def place(self, word, r, c, d):
        dr, dc = STEP[d]
        for i, ch in enumerate(word):
            cell = (r + i * dr, c + i * dc)
            self.cells[cell] = ch
            self.dirs.setdefault(cell, set()).add(d)
        self.words.append((word, r, c, d))

    def positions(self, word):
        seen = set()
        for (r, c), ch in self.cells.items():
            for i, wch in enumerate(word):
                if wch != ch:
                    continue
                for d in (ACROSS, DOWN):
                    if d in self.dirs[(r, c)]:
                        continue
                    dr, dc = STEP[d]
                    pos = (r - i * dr, c - i * dc, d)
                    if pos not in seen:
                        seen.add(pos)
                        yield pos

    def best_position(self, word, rng):
        """Most crossings, then smallest bounding-box area, then most square."""
        best, best_key = None, None
        for r, c, d in self.positions(word):
            x = self.check(word, r, c, d)
            if x < 0:
                continue
            r0, r1, c0, c1 = self.bbox()
            dr, dc = STEP[d]
            er, ec = r + (len(word) - 1) * dr, c + (len(word) - 1) * dc
            h = max(r1, er) - min(r0, r) + 1
            w = max(c1, ec) - min(c0, c) + 1
            key = (x, -h * w, -abs(h - w), rng.random())
            if best_key is None or key > best_key:
                best, best_key = (r, c, d), key
        return best


def quality(g: Grid, max_words: int) -> tuple[float, dict]:
    r0, r1, c0, c1 = g.bbox()
    rows, cols = r1 - r0 + 1, c1 - c0 + 1
    n = len(g.words)
    crossings = sum(1 for s in g.dirs.values() if len(s) == 2)
    inter = min(crossings / max(n - 1, 1), 1.5) / 1.5
    density = len(g.cells) / (rows * cols)
    square = min(rows, cols) / max(rows, cols)
    fill = n / max_words
    q = 0.35 * inter + 0.25 * density + 0.20 * square + 0.20 * fill
    return round(q, 4), dict(rows=rows, cols=cols, crossings=crossings,
                            density=round(density, 3), square=round(square, 3))


# ---------------------------------------------------------------- level mix
def roles_for(level: str) -> dict[str, str]:
    i = level_index(level)
    out = {level: "target"}
    if level != "A1":
        out[POOL_LEVELS[i - 1]] = "lower"
    if i + 1 < len(POOL_LEVELS):
        out[POOL_LEVELS[i + 1]] = "upper"
    return out


def mix_ok(counts: Counter, n: int, target_share: float, max_upper: int) -> bool:
    return counts["upper"] <= max_upper and counts["target"] >= math.floor(n * target_share + 1e-9)


def max_feasible_words(T: int, L: int, U: int, cap: int, target_share: float, max_upper: int) -> int:
    for n in range(min(cap, T + L + min(U, max_upper)), 0, -1):
        need_t = max(math.floor(n * target_share + 1e-9), n - L - min(U, max_upper))
        if need_t <= T:
            return n
    return 0


# ---------------------------------------------------------------- one puzzle
def build_one(seed_word, cands, roles, level_of, max_words, target_share, max_upper, rng, usage=None):
    g = Grid()
    d0 = ACROSS if rng.random() < 0.7 else DOWN
    g.place(seed_word, 0, 0, d0)
    counts = Counter({roles[level_of[seed_word]]: 1})
    by_role = defaultdict(list)
    for w in cands:
        if w != seed_word:
            by_role[roles[level_of[w]]].append(w)
    for lst in by_role.values():
        rng.shuffle(lst)
        if usage is None:
            lst.sort(key=lambda w: -len(w) + rng.random() * 2.5)  # prefer longer, with noise
        else:  # balance: prefer words used in few puzzles so far, then longer
            lst.sort(key=lambda w: 2.0 * min(usage[w], 5) - len(w) + rng.random() * 2.5)
    queue = by_role["target"] + by_role["lower"] + by_role["upper"]
    placed_roles = {seed_word: roles[level_of[seed_word]]}
    for _pass in range(2):
        for w in queue:
            if len(g.words) >= max_words or w in placed_roles:
                continue
            role = roles[level_of[w]]
            trial = counts.copy()
            trial[role] += 1
            if not mix_ok(trial, len(g.words) + 1, target_share, max_upper):
                continue
            pos = g.best_position(w, rng)
            if pos is None:
                continue
            g.place(w, *pos)
            counts = trial
            placed_roles[w] = role
    return g, placed_roles


# ---------------------------------------------------------------- run
def run(scenario: str, seeds: str, balance: bool, cfg: dict, out_dir: Path, relaxed: bool = False) -> dict:
    global MIN_WORDS
    MIN_WORDS = MIN_WORDS_RELAXED if relaxed else MIN_WORDS_STRICT
    tag = f"{scenario}_{seeds}{'_bal' if balance else ''}{'_relaxed' if relaxed else ''}"
    lang = load_language(cfg["languages"]["target"], ROOT / "languages")
    lim = cfg["limits"]
    min_len, max_len = lim["word_min_len"], lim["word_max_len"]
    mix = cfg["puzzle"]["level_mix"]
    target_share, max_upper = float(mix["target"]), int(mix["max_upper_words"])
    seed = int(cfg["puzzle"]["random_seed"])

    pool = load_pool(ROOT / "build" / "pipeline.db", scenario, lang, min_len, max_len)
    idx = build_anagram_index(pool)
    level_of = {w: l.level for w, l in pool.items()}
    senses = {l.lexeme_id: SenseInfo(l.lexeme_id, l.lexeme_id, w, l.level) for w, l in pool.items()}
    vpool = {w: l.lexeme_id for w, l in pool.items()}
    vctx = ValidationContext(lang=lang, min_len=min_len, max_len=max_len, levels=POOL_LEVELS,
                             level_mix=mix, senses=senses, pool=vpool, require_complete_bonus=True)

    puzzles, failures = [], []
    stats = {"scenario": scenario, "seeds": seeds, "balance": balance, "relaxed_min_words": relaxed,
             "min_words": MIN_WORDS, "max_words": MAX_WORDS, "tag": tag, "pool_size": {lv: sum(1 for l in pool.values() if l.level == lv)
                                                  for lv in POOL_LEVELS}, "levels": {}}
    for level in PUZZLE_LEVELS:
        t0 = time.time()
        roles = roles_for(level)
        targets = sorted(w for w, lv in level_of.items() if lv == level)
        wheels: dict[str, list[str]] = defaultdict(list)
        seed_words = targets if seeds == "target" else sorted(
            w for w, lv in level_of.items() if lv in roles and len(w) >= 4)
        for w in seed_words:
            wheels[signature(w)].append(w)
        fail_reasons = Counter()
        level_puzzles = []
        usage = Counter() if balance else None
        order = sorted(wheels)
        random.Random(f"{seed}:order:{level}").shuffle(order)
        for wsig in order:
            size = len(wsig)
            mn, mx = MIN_WORDS[size], MAX_WORDS[size]
            cands = [w for w in spellable(wsig, idx, min_len) if level_of[w] in roles]
            rc = Counter(roles[level_of[w]] for w in cands)
            if rc["target"] == 0:
                fail_reasons["no_target_word"] += 1
                failures.append((level, wsig, "no_target_word", len(cands)))
                continue
            nmax = max_feasible_words(rc["target"], rc["lower"], rc["upper"], mx, target_share, max_upper)
            if len(cands) < mn:
                fail_reasons["too_few_words"] += 1
                failures.append((level, wsig, "too_few_words", len(cands)))
                continue
            if nmax < mn:
                fail_reasons["level_mix"] += 1
                failures.append((level, wsig, "level_mix", len(cands)))
                continue
            rng = random.Random(f"{seed}:{scenario}:{level}:{wsig}")
            best = None
            longest = sorted(w for w in cands if len(w) == size)
            tgt_longest = [w for w in longest if roles[level_of[w]] == "target"]
            for _ in range(ATTEMPTS):
                seed_word = rng.choice(tgt_longest or longest)
                g, placed = build_one(seed_word, cands, roles, level_of, mx, target_share, max_upper, rng, usage)
                if len(g.words) < mn:
                    continue
                q, geo = quality(g, mx)
                key = (q, len(g.words))
                if best is None or key > best[0]:
                    best = (key, g, placed, geo)
            if best is None:
                fail_reasons["placement"] += 1
                failures.append((level, wsig, "placement", len(cands)))
                continue
            (q, _), g, placed, geo = best
            r0, _, c0, _ = g.bbox()
            words = [PuzzleWord(w.upper(), r - r0, c - c0, d, sense_id=pool[w].lexeme_id,
                                level_role=placed[w], cefr=level_of[w]) for w, r, c, d in g.words]
            grid_set = {w for w, *_ in g.words}
            bonus = [BonusWord(b.upper(), pool[b].lexeme_id)
                     for b in spellable(wsig, idx, min_len) if b not in grid_set]
            wheel = "".join(sorted(wsig)).upper()
            p = Puzzle(target_lang=lang.code, cefr=level, wheel=wheel, rows=geo["rows"], cols=geo["cols"],
                       words=words, bonus_words=bonus, quality=q)
            issues = validate_puzzle(p, vctx)
            if issues:
                fail_reasons["validator_rejected"] += 1
                failures.append((level, wsig, "validator:" + ";".join(i.code for i in issues), len(cands)))
                continue
            level_puzzles.append((p, geo))
            if usage is not None:
                usage.update(w.answer.lower() for w in p.words)
        puzzles.extend(level_puzzles)

        # coverage: target lemmas used as a grid word at least once
        used = Counter(w.answer.lower() for p, _ in level_puzzles for w in p.words if w.level_role == "target")
        covered = [w for w in targets if w in used]
        qs = [p.quality for p, _ in level_puzzles]
        stats["levels"][level] = {
            "target_lemmas": len(targets),
            "distinct_wheels": len(wheels),
            "puzzles": len(level_puzzles),
            "weak_puzzles": sum(q < GOOD_QUALITY for q in qs),
            "lemmas_in_any_role": len({w.answer.lower() for p, _ in level_puzzles for w in p.words}),
            "fail_reasons": dict(fail_reasons),
            "target_coverage": len(covered),
            "target_coverage_pct": round(100 * len(covered) / max(len(targets), 1), 1),
            "uncovered_sample": [w for w in targets if w not in used][:40],
            "by_wheel_size": dict(sorted(Counter(len(p.wheel) for p, _ in level_puzzles).items())),
            "words_per_puzzle": dict(sorted(Counter(len(p.words) for p, _ in level_puzzles).items())),
            "role_counts": dict(Counter(w.level_role for p, _ in level_puzzles for w in p.words)),
            "quality_mean": round(sum(qs) / len(qs), 3) if qs else None,
            "quality_quartiles": [round(sorted(qs)[int(len(qs) * f)], 3) for f in (0.25, 0.5, 0.75)] if qs else None,
            "bonus_mean": round(sum(len(p.bonus_words) for p, _ in level_puzzles) / max(len(level_puzzles), 1), 2),
            "grid_mean": [round(sum(g["rows"] for _, g in level_puzzles) / max(len(level_puzzles), 1), 2),
                          round(sum(g["cols"] for _, g in level_puzzles) / max(len(level_puzzles), 1), 2)],
            "most_used_targets": used.most_common(10),
            "target_use_hist": dict(sorted(Counter(min(v, 10) for v in used.values()).items())),
            "seconds": round(time.time() - t0, 1),
        }
        print(f"[{tag}] {level}: {len(level_puzzles)} puzzles "
              f"({stats['levels'][level]['weak_puzzles']} weak), coverage "
              f"{stats['levels'][level]['target_coverage_pct']}%, fails {dict(fail_reasons)}", flush=True)

    write_db(out_dir / f"puzzles_{tag}.db", puzzles, pool)
    write_samples(out_dir / f"samples_{tag}.txt", puzzles)
    with open(out_dir / f"failures_{tag}.csv", "w", encoding="utf-8") as f:
        f.write("level,wheel,reason,candidate_words\n")
        for lv, ws, reason, n in failures:
            f.write(f"{lv},{ws.upper()},{reason},{n}\n")
    (out_dir / f"stats_{tag}.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    return stats


def write_db(path: Path, puzzles, pool):
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript("""
    CREATE TABLE puzzles(puzzle_id INTEGER PRIMARY KEY, target_lang TEXT, cefr TEXT, wheel TEXT,
                         rows INTEGER, cols INTEGER, quality REAL);
    CREATE TABLE puzzle_words(puzzle_id INTEGER, lexeme_id INTEGER, answer TEXT, cefr TEXT,
                              row INTEGER, col INTEGER, direction TEXT, level_role TEXT);
    CREATE TABLE puzzle_bonus_words(puzzle_id INTEGER, lexeme_id INTEGER, word TEXT, cefr TEXT);
    CREATE INDEX ix_pw ON puzzle_words(puzzle_id);
    CREATE INDEX ix_pl ON puzzles(target_lang, cefr);
    """)
    lvl = {l.lexeme_id: l.level for l in pool.values()}
    for pid, (p, _) in enumerate(puzzles, 1):
        con.execute("INSERT INTO puzzles VALUES (?,?,?,?,?,?,?)",
                    (pid, p.target_lang, p.cefr, p.wheel, p.rows, p.cols, p.quality))
        con.executemany("INSERT INTO puzzle_words VALUES (?,?,?,?,?,?,?,?)",
                        [(pid, w.sense_id, w.answer, w.cefr, w.row, w.col, w.direction, w.level_role)
                         for w in p.words])
        con.executemany("INSERT INTO puzzle_bonus_words VALUES (?,?,?,?)",
                        [(pid, b.lexeme_id, b.word, lvl[b.lexeme_id]) for b in p.bonus_words])
    con.commit()
    con.close()


def write_samples(path: Path, puzzles, per_level: int = 8):
    by_level = defaultdict(list)
    for p, _ in puzzles:
        by_level[p.cefr].append(p)
    lines = []
    for level in PUZZLE_LEVELS:
        ps = sorted(by_level[level], key=lambda p: -p.quality)
        if not ps:
            continue
        # spread: best, median-ish, weakest
        pick = ps[:3] + ps[len(ps) // 2: len(ps) // 2 + 3] + ps[-2:]
        lines.append(f"==================== {level} ({len(ps)} puzzles) ====================")
        for p in pick[:per_level]:
            lines.append(f"\nwheel {p.wheel}  quality {p.quality}  {p.rows}x{p.cols}")
            lines += ["   " + " ".join(row) for row in p.render()]
            lines.append("   words: " + ", ".join(f"{w.answer}({w.cefr})" for w in p.words))
            lines.append("   bonus: " + (", ".join(b.word for b in p.bonus_words) or "-"))
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", choices=["content", "all"], default="content",
                    help="content = function words (pronoun, preposition...) excluded; all = every POS")
    ap.add_argument("--seeds", choices=["target", "any"], default="any",
                    help="target = wheels only from target-level words; any = from any allowed-level word")
    ap.add_argument("--no-balance", action="store_true", help="do not prefer rarely used words")
    ap.add_argument("--relaxed", action="store_true", help="one word fewer minimum for 5–7 letter wheels")
    ap.add_argument("--study", action="store_true", help="run all comparison configurations")
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    out = HERE / "out"
    out.mkdir(exist_ok=True)
    configs = STUDY if a.study else [(a.scenario, a.seeds, not a.no_balance, a.relaxed)]
    for sc, sd, bal, rel in configs:
        run(sc, sd, bal, cfg, out, rel)


STUDY = [
    ("content", "target", False, False),  # 1 baseline: wheel from a target word, no balancing
    ("content", "target", True, False),   # 2 + prefer rarely used words
    ("content", "any", True, False),      # 3 + wheels from any allowed-level word  (main result)
    ("all", "any", True, False),          # 4 same as 3 but function words allowed
    ("content", "any", True, True),       # 5 same as 3, one word fewer minimum (sensitivity)
]


if __name__ == "__main__":
    main()
