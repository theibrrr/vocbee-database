"""Puzzle stage: crossword puzzles built from content.db (no API, deterministic).

Rules (docs/decisions.md 7, 10, 13, 14, 59 and 70; config.yaml → puzzle, per-level overrides in puzzle.levels):
  * wheel 5–9 letters (decision 70; 5–7 before); 4–8 grid words per puzzle; grid at most 9 × 9
  * at least 2 target-level words (C1: 1) and at most 1 upper-level word per puzzle
  * a level may borrow at most 25 % × N distinct words from each neighbouring
    level (N = the level's own words; C1: 50 %)
  * a word is a grid word in at most 5 puzzles of the same level
  * function words (pronoun, determiner, …) and blocklisted words never go on
    the grid
The learning unit is the sense: every grid word carries the sense it teaches
(the word's most common game-eligible sense at the role's level).

The grid engine follows puzzle_investigate/generate_puzzles(_v2).py:
pass 1 is a greedy set cover (always the wheel that can teach the most
not-yet-seen target words), pass 2 adds practice puzzles from what is left.
Puzzles of a level are then ordered easy → hard (wheel size, word count).

Puzzle IDs are permanent: lang_no × 1 000 000 + level_no × 10 000 + n
(en A1 → 1 010 001 …). Generated puzzles are frozen in data/puzzles/<lang>.json;
`export` copies that file into content.db, so a rebuild keeps them.
"""

from __future__ import annotations

import heapq
import json
import random
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

ACROSS, DOWN = "across", "down"
STEP = {ACROSS: (0, 1), DOWN: (1, 0)}
LEVELS = ["A1", "A2", "B1", "B2", "C1"]
FUNCTION_POS = {"pronoun", "determiner", "conjunction", "preposition",
                "numeral", "interjection", "modal", "particle"}
LANG_NO = {"en": 1, "tr": 2, "de": 3, "es": 4, "fr": 5}


@dataclass(frozen=True)
class Rules:
    wheel_sizes: tuple[int, ...] = (5, 6, 7)
    min_words: tuple[tuple[int, int], ...] = ((5, 4), (6, 5), (7, 5))
    max_words: tuple[tuple[int, int], ...] = ((5, 6), (6, 7), (7, 8))
    min_word_len: int = 3
    max_dim: int = 9
    min_target_words: int = 2
    max_upper_words: int = 1
    borrow_share: float = 0.15
    max_uses_per_level: int = 3
    attempts: int = 30
    seed: int = 42

    def min_for(self, size: int) -> int:
        return dict(self.min_words)[size]

    def max_for(self, size: int) -> int:
        return dict(self.max_words)[size]

    @staticmethod
    def from_config(puzzle_cfg: dict, level: str | None = None) -> "Rules":
        """level: apply config puzzle.levels.<level> on top of the common rules (decision 70)."""
        if level:
            over = (puzzle_cfg.get("levels") or {}).get(level) or {}
            merged = {**puzzle_cfg, **over}
            for k in ("per_puzzle", "borrow", "min_words", "max_words"):
                if k in over:
                    merged[k] = {**puzzle_cfg.get(k, {}), **over[k]}
            puzzle_cfg = merged
        r = Rules()
        per = puzzle_cfg.get("per_puzzle", {})
        return Rules(
            wheel_sizes=tuple(puzzle_cfg.get("wheel_sizes", r.wheel_sizes)),
            min_words=tuple(sorted((int(k), int(v)) for k, v in puzzle_cfg.get("min_words", dict(r.min_words)).items())),
            max_words=tuple(sorted((int(k), int(v)) for k, v in puzzle_cfg.get("max_words", dict(r.max_words)).items())),
            max_dim=int(puzzle_cfg.get("max_grid", r.max_dim)),
            min_target_words=int(per.get("min_target_words", r.min_target_words)),
            max_upper_words=int(per.get("max_upper_words", r.max_upper_words)),
            borrow_share=float(puzzle_cfg.get("borrow", {}).get("lower_share", r.borrow_share)),
            max_uses_per_level=int(puzzle_cfg.get("max_uses_per_level", r.max_uses_per_level)),
            seed=int(puzzle_cfg.get("random_seed", r.seed)),
        )

    def as_dict(self) -> dict:
        return self.__dict__ | {"min_words": dict(self.min_words), "max_words": dict(self.max_words)}


def rules_by_level(puzzle_cfg: dict, levels: list[str]) -> dict[str, Rules]:
    return {lv: Rules.from_config(puzzle_cfg, lv) for lv in levels}


def _for(rules: "Rules | dict[str, Rules]", level: str) -> Rules:
    return rules[level] if isinstance(rules, dict) else rules


# ---------------------------------------------------------------- word pool
@dataclass
class Entry:
    """One grid word (play form) and the sense it teaches at each level."""
    play_form: str
    word_id: int
    sense_at: dict[str, int] = field(default_factory=dict)  # cefr -> sense_id


def load_entries(con: sqlite3.Connection, lang: str, blocklist: set[str],
                 natives: list[str] | None = None) -> dict[str, Entry]:
    """natives (decision 65): a grid sense needs a primary translation into every native language of the target
    (summary popup and hint 2 for each pair; puzzle_data_contract §3)."""
    need = ""
    args: list = [lang]
    if natives:
        q = ",".join("?" * len(natives))
        need = (f" AND (SELECT COUNT(DISTINCT t.native_lang) FROM translations t WHERE t.sense_id = s.sense_id "
                f"AND t.rank = 1 AND t.native_lang IN ({q})) = ?")
        args += [*natives, len(natives)]
    rows = con.execute(
        f"""SELECT w.word_id, w.play_form, w.lemma, s.sense_id, s.cefr, s.pos, COALESCE(s.commonness, 99)
           FROM senses s JOIN words w USING(word_id)
           WHERE w.lang = ? AND s.status = 'active' AND s.game_eligible = 1 AND w.play_form IS NOT NULL{need}
           ORDER BY w.word_id, s.cefr, COALESCE(s.commonness, 99), s.sense_id""",
        args,
    ).fetchall()
    entries: dict[str, Entry] = {}
    for word_id, play_form, lemma, sense_id, cefr, pos, _ in rows:
        if pos in FUNCTION_POS or lemma.lower() in blocklist:
            continue
        e = entries.get(play_form)
        if e is None:
            e = entries[play_form] = Entry(play_form, word_id)
        elif e.word_id != word_id:
            continue  # two words with the same play form: keep the first one
        e.sense_at.setdefault(cefr, sense_id)  # rows are ordered: most common first
    return entries


def load_bonus_index(con: sqlite3.Connection, lang: str, blocklist: set[str], min_len: int) -> dict[str, list[tuple[str, int]]]:
    idx: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for word_id, play_form, lemma in con.execute(
            "SELECT word_id, play_form, lemma FROM words WHERE lang = ? AND play_form IS NOT NULL ORDER BY word_id", (lang,)):
        if len(play_form) >= min_len and lemma.lower() not in blocklist:
            idx[signature(play_form)].append((play_form, word_id))
    return idx


def signature(word: str) -> str:
    return "".join(sorted(word))


def spellable(wheel_sig: str, idx: dict[str, list], min_len: int) -> list:
    out: dict = {}
    letters = list(wheel_sig)
    for k in range(min_len, len(letters) + 1):
        for combo in set(combinations(letters, k)):
            for item in idx.get("".join(combo), ()):
                out[item if isinstance(item, str) else item[0]] = item
    return [out[k] for k in sorted(out)]


# ---------------------------------------------------------------- grid engine
@dataclass
class Grid:
    max_dim: int
    cells: dict = field(default_factory=dict)      # (r, c) -> letter
    dirs: dict = field(default_factory=dict)       # (r, c) -> set(direction)
    words: list = field(default_factory=list)      # (word, r, c, direction)

    def bbox(self):
        rs = [r for r, _ in self.cells]
        cs = [c for _, c in self.cells]
        return min(rs), max(rs), min(cs), max(cs)

    def check(self, word, r, c, d) -> int:
        """Crossings if `word` fits at (r, c, d), else -1."""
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
            elif (cell[0] + dc, cell[1] + dr) in self.cells or (cell[0] - dc, cell[1] - dr) in self.cells:
                return -1
        if self.words and crossings == 0:
            return -1
        if self.cells:
            r0, r1, c0, c1 = self.bbox()
            er, ec = r + (len(word) - 1) * dr, c + (len(word) - 1) * dc
            if max(r1, er) - min(r0, r) + 1 > self.max_dim or max(c1, ec) - min(c0, c) + 1 > self.max_dim:
                return -1
        return crossings

    def place(self, word, r, c, d):
        dr, dc = STEP[d]
        for i, ch in enumerate(word):
            cell = (r + i * dr, c + i * dc)
            self.cells[cell] = ch
            self.dirs.setdefault(cell, set()).add(d)
        self.words.append((word, r, c, d))

    def best_position(self, word, rng):
        """Most crossings, then smallest bounding box, then most square."""
        best, best_key, seen = None, None, set()
        for (r, c), ch in list(self.cells.items()):
            for i, wch in enumerate(word):
                if wch != ch:
                    continue
                for d in (ACROSS, DOWN):
                    if d in self.dirs[(r, c)]:
                        continue
                    dr, dc = STEP[d]
                    pos = (r - i * dr, c - i * dc, d)
                    if pos in seen:
                        continue
                    seen.add(pos)
                    x = self.check(word, *pos)
                    if x < 0:
                        continue
                    r0, r1, c0, c1 = self.bbox()
                    er, ec = pos[0] + (len(word) - 1) * dr, pos[1] + (len(word) - 1) * dc
                    h = max(r1, er) - min(r0, pos[0]) + 1
                    w = max(c1, ec) - min(c0, pos[1]) + 1
                    key = (x, -h * w, -abs(h - w), rng.random())
                    if best_key is None or key > best_key:
                        best, best_key = pos, key
        return best


def quality(g: Grid, max_words: int) -> tuple[float, int, int]:
    r0, r1, c0, c1 = g.bbox()
    rows, cols = r1 - r0 + 1, c1 - c0 + 1
    n = len(g.words)
    crossings = sum(1 for s in g.dirs.values() if len(s) == 2)
    inter = min(crossings / max(n - 1, 1), 1.5) / 1.5
    density = len(g.cells) / (rows * cols)
    square = min(rows, cols) / max(rows, cols)
    fill = n / max_words
    return round(0.35 * inter + 0.25 * density + 0.20 * square + 0.20 * fill, 4), rows, cols


# ---------------------------------------------------------------- one level
def roles_for(level: str, levels: list[str]) -> dict[str, str]:
    i = LEVELS.index(level)
    out = {level: "target"}
    if i > 0 and LEVELS[i - 1] in levels:
        out[LEVELS[i - 1]] = "lower"
    if i + 1 < len(LEVELS) and LEVELS[i + 1] in levels:
        out[LEVELS[i + 1]] = "upper"
    return out


def level_candidates(entries: dict[str, Entry], level: str, levels: list[str]) -> dict[str, tuple[str, int]]:
    """play_form -> (role, sense_id) for one puzzle level; target beats lower beats upper."""
    roles = roles_for(level, levels)
    out = {}
    for pf, e in entries.items():
        for lv, role in sorted(roles.items(), key=lambda kv: ("target", "lower", "upper").index(kv[1])):
            if lv in e.sense_at:
                out[pf] = (role, e.sense_at[lv])
                break
    return out


def build_level(level: str, entries: dict[str, Entry], levels: list[str], rules: Rules, lang: str,
                bonus_idx: dict[str, list[tuple[str, int]]], *,
                preserved: list[dict] | None = None, max_new: int | None = None) -> tuple[list[dict], dict]:
    cand = level_candidates(entries, level, levels)
    role_of = {pf: r for pf, (r, _) in cand.items()}
    sense_of = {pf: s for pf, (_, s) in cand.items()}
    targets = sorted(pf for pf, r in role_of.items() if r == "target")
    n_targets = len(targets)
    borrow_limit = int(n_targets * rules.borrow_share)
    idx: dict[str, list[str]] = defaultdict(list)
    for pf in role_of:
        if len(pf) >= rules.min_word_len:
            idx[signature(pf)].append(pf)
    wheels = sorted({signature(pf) for pf in role_of if len(pf) in rules.wheel_sizes})
    cache = {s: spellable(s, idx, rules.min_word_len) for s in wheels}
    tie_rng = random.Random(f"{rules.seed}:{lang}:{level}:order")
    tie = {s: tie_rng.random() for s in wheels}

    usage: Counter = Counter()
    borrowed: dict[str, set] = defaultdict(set)   # role -> borrowed play forms
    used_wheels: set[str] = set()
    # Repair only: frozen, unaffected puzzles consume the same repetition and
    # borrowing budgets as newly built ones. Their payloads and IDs stay intact.
    for p in preserved or []:
        used_wheels.add(signature(p["wheel"]))
        for w in p["words"]:
            usage[w["answer"]] += 1
            if w["level_role"] != "target":
                borrowed[w["level_role"]].add(w["answer"])
    built: list[tuple[str, Grid, dict, float, int, int]] = []
    fails: Counter = Counter()

    def available(pf):
        return usage[pf] < rules.max_uses_per_level

    def borrow_ok(pf, placed):
        role = role_of[pf]
        if role == "target":
            return True
        if role == "upper" and sum(1 for r in placed.values() if r == "upper") >= rules.max_upper_words:
            return False
        have = borrowed[role] | {w for w, r in placed.items() if r == role}
        return pf in have or len(have) + 1 <= borrow_limit

    def build_one(seed_word, cands, max_words, rng):
        g = Grid(rules.max_dim)
        g.place(seed_word, 0, 0, ACROSS if rng.random() < 0.7 else DOWN)
        placed = {seed_word: role_of[seed_word]}
        by_role = defaultdict(list)
        for w in cands:
            if w != seed_word:
                by_role["target" if role_of[w] == "target" else "neighbor"].append(w)
        for lst in by_role.values():
            rng.shuffle(lst)
            lst.sort(key=lambda w: 3.0 * usage[w] - len(w) + rng.random() * 2.5)
        for _ in range(2):
            for w in by_role["target"] + by_role["neighbor"]:
                if len(g.words) >= max_words or w in placed or not borrow_ok(w, placed):
                    continue
                pos = g.best_position(w, rng)
                if pos is None:
                    continue
                g.place(w, *pos)
                placed[w] = role_of[w]
        return g, placed

    def try_wheel(s, pass_no):
        size = len(s)
        mn, mx = rules.min_for(size), rules.max_for(size)
        cands = [w for w in cache[s] if available(w)]
        if len(cands) < mn:
            fails["too_few_words"] += 1
            return False
        longest = sorted(w for w in cands if len(w) == size)
        if not longest:
            fails["longest_word_used_up"] += 1
            return False
        new_targets = {w for w in cands if role_of[w] == "target" and usage[w] == 0}
        if pass_no == 1 and not new_targets:
            return False
        seeds = [w for w in longest if role_of[w] == "target"] or [w for w in longest if borrow_ok(w, {})]
        if not seeds:
            fails["no_seed"] += 1
            return False
        rng = random.Random(f"{rules.seed}:{lang}:{level}:{s}:{pass_no}")
        best = None
        for _ in range(rules.attempts):
            g, placed = build_one(rng.choice(seeds), cands, mx, rng)
            n_target = sum(1 for r in placed.values() if r == "target")
            n_upper = sum(1 for r in placed.values() if r == "upper")
            if len(g.words) < mn or n_target < rules.min_target_words or n_upper > rules.max_upper_words:
                continue
            new_n = len(set(placed) & new_targets)
            if pass_no == 1 and not new_n:
                continue
            q, rows, cols = quality(g, mx)
            key = (new_n if pass_no == 1 else 0, q, len(g.words))
            if best is None or key > best[0]:
                best = (key, g, placed, q, rows, cols)
        if best is None:
            fails["no_valid_layout"] += 1
            return False
        _, g, placed, q, rows, cols = best
        built.append((s, g, placed, q, rows, cols))
        used_wheels.add(s)
        for w, role in placed.items():
            usage[w] += 1
            if role != "target":
                borrowed[role].add(w)
        return True

    def new_score(s):
        return sum(1 for w in cache[s] if role_of[w] == "target" and usage[w] == 0 and available(w))

    heap = [(-new_score(s), len(cache[s]), tie[s], s) for s in wheels]
    heapq.heapify(heap)
    while heap:
        if max_new is not None and len(built) >= max_new:
            break
        _, nc, tb, s = heapq.heappop(heap)
        if s in used_wheels:
            continue
        cur = new_score(s)
        if cur == 0:
            continue
        if heap and cur < -heap[0][0]:
            heapq.heappush(heap, (-cur, nc, tb, s))
            continue
        try_wheel(s, 1)
    for s in sorted(wheels, key=lambda s: (len(cache[s]), tie[s])):
        if max_new is not None and len(built) >= max_new:
            break
        if s not in used_wheels:
            try_wheel(s, 2)

    # easy → hard: smaller wheel first, then fewer words, then better quality
    built.sort(key=lambda b: (len(b[0]), len(b[1].words), -b[3], b[0]))
    base = LANG_NO[lang] * 1_000_000 + (LEVELS.index(level) + 1) * 10_000
    puzzles = []
    for n, (s, g, placed, q, rows, cols) in enumerate(built, start=1):
        r0, _, c0, _ = g.bbox()
        grid_words = [pf for pf, *_ in g.words]
        longest = max(grid_words, key=len)
        wrng = random.Random(f"{rules.seed}:{lang}:{level}:{s}:wheel")
        wheel = list(s)
        for _ in range(10):  # a shuffled wheel that does not spell the long word
            wrng.shuffle(wheel)
            if "".join(wheel) != longest:
                break
        bonus = [wid for pf, wid in spellable(s, bonus_idx, rules.min_word_len) if pf not in placed]
        puzzles.append({
            "puzzle_id": base + n,
            "cefr": level,
            "wheel": "".join(wheel),
            "rows": rows,
            "cols": cols,
            "quality": q,
            "words": [{"answer": pf, "row": r - r0, "col": c - c0, "direction": d,
                       "sense_id": sense_of[pf], "level_role": placed[pf]} for pf, r, c, d in g.words],
            "bonus_word_ids": bonus,
        })
    covered = {w for _, _, placed, *_ in built for w, r in placed.items() if r == "target"}
    stats = {
        "puzzles": len(puzzles),
        "target_words": n_targets,
        "target_covered": len(covered),
        "coverage_pct": round(100 * len(covered) / max(n_targets, 1), 1),
        "borrowed": {k: len(v) for k, v in borrowed.items()},
        "borrow_limit": borrow_limit,
        "by_wheel": dict(sorted(Counter(len(p["wheel"]) for p in puzzles).items())),
        "by_words": dict(sorted(Counter(len(p["words"]) for p in puzzles).items())),
        "quality_mean": round(sum(p["quality"] for p in puzzles) / max(len(puzzles), 1), 3),
        "fails": dict(fails),
    }
    return puzzles, stats


def generate(con: sqlite3.Connection, lang: str, levels: list[str], rules: "Rules | dict[str, Rules]",
             blocklist: set[str], log=print, natives: list[str] | None = None,
             only: list[str] | None = None) -> tuple[list[dict], dict]:
    """only: build just these levels (decision 65: English keeps its frozen A1–B2 set and gets C1);
    `levels` still defines the neighbours a level may borrow from.
    rules: one set for every level, or one per level (decision 70: rules_by_level)."""
    entries = load_entries(con, lang, blocklist, natives)
    bonus_idx = load_bonus_index(con, lang, blocklist, min(_for(rules, lv).min_word_len for lv in (only or levels)))
    all_puzzles, stats = [], {}
    for level in (only or levels):
        lr = _for(rules, level)
        puzzles, st = build_level(level, entries, levels, lr, lang, bonus_idx)
        for p in puzzles:
            problems = check_puzzle(p, lr)
            if problems:
                raise ValueError(f"puzzle {p['puzzle_id']} breaks the contract: {problems}")
        all_puzzles.extend(puzzles)
        stats[level] = st
        log(f"  {level}: {st['puzzles']} bulmaca, hedef kelime kapsamı %{st['coverage_pct']} "
            f"({st['target_covered']}/{st['target_words']}), ödünç {st['borrowed']} (sınır {st['borrow_limit']}), "
            f"kalite ort. {st['quality_mean']}")
    return all_puzzles, stats


# ---------------------------------------------------------------- contract checks
def check_puzzle(p: dict, rules: Rules) -> list[str]:
    """What the app expects (vocbee-app/docs/puzzle_data_contract.md). Empty list = ok."""
    out = []
    wheel = p["wheel"]
    words = p["words"]
    if len(wheel) not in rules.wheel_sizes:
        out.append(f"wheel size {len(wheel)}")
    if not 4 <= len(words) <= 8:
        out.append(f"{len(words)} words")
    if p["rows"] > rules.max_dim or p["cols"] > rules.max_dim:
        out.append(f"grid {p['rows']}x{p['cols']}")
    answers = [w["answer"] for w in words]
    if len(set(answers)) != len(answers):
        out.append("duplicate answer")
    if len({w["sense_id"] for w in words}) != len(words):
        out.append("duplicate sense")
    wc = Counter(wheel)
    cells: dict[tuple[int, int], str] = {}
    owner: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, w in enumerate(words):
        a = w["answer"]
        if len(a) < rules.min_word_len or Counter(a) - wc:
            out.append(f"{a} not spellable from {wheel}")
        dr, dc = STEP[w["direction"]]
        for k, ch in enumerate(a):
            cell = (w["row"] + k * dr, w["col"] + k * dc)
            if not (0 <= cell[0] < p["rows"] and 0 <= cell[1] < p["cols"]):
                out.append(f"{a} out of bounds")
                break
            if cells.get(cell, ch) != ch:
                out.append(f"letter clash at {cell}")
            cells[cell] = ch
            owner[cell].append(i)
    # every run of 2+ letters in a row/column must be exactly one grid word
    word_at = {(w["row"], w["col"], w["direction"]): w["answer"] for w in words}
    for d, (dr, dc) in STEP.items():
        for (r, c) in cells:
            if (r - dr, c - dc) in cells:
                continue
            run, k = "", 0
            while (r + k * dr, c + k * dc) in cells:
                run += cells[(r + k * dr, c + k * dc)]
                k += 1
            if len(run) >= 2 and word_at.get((r, c, d)) != run:
                out.append(f"stray letters '{run}' at {(r, c)} {d}")
    # one connected grid
    if words:
        adj = defaultdict(set)
        for ids in owner.values():
            for a in ids:
                adj[a].update(ids)
        seen, stack = {0}, [0]
        while stack:
            for n in adj[stack.pop()]:
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        if len(seen) != len(words):
            out.append("grid not connected")
    roles = Counter(w["level_role"] for w in words)
    if roles["target"] < rules.min_target_words:
        out.append("too few target words")
    if roles["upper"] > rules.max_upper_words:
        out.append("too many upper words")
    if p["rows"] != 1 + max(r for r, _ in cells) or p["cols"] != 1 + max(c for _, c in cells):
        out.append("grid size is not the bounding box")
    return out


# ---------------------------------------------------------------- frozen file + content.db
def save_frozen(path: Path, lang: str, puzzles: list[dict], stats: dict, rules: "Rules | dict[str, Rules]",
                generated_at: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rd = {lv: r.as_dict() for lv, r in rules.items()} if isinstance(rules, dict) else rules.as_dict()
    data = {"lang": lang, "generated_at": generated_at, "rules": rd, "stats": stats, "puzzles": puzzles}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def load_frozen(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def apply_puzzles(con: sqlite3.Connection, lang: str, puzzles: list[dict]) -> dict:
    """Replaces the language's puzzles in a content.db. Puzzles whose senses are
    no longer active (or whose answer no longer matches play_form) are skipped."""
    sense_ok = {
        sid: pf for sid, pf in con.execute(
            "SELECT s.sense_id, w.play_form FROM senses s JOIN words w USING(word_id) "
            "WHERE w.lang = ? AND s.status = 'active' AND s.game_eligible = 1", (lang,))
    }
    word_ids = {wid for (wid,) in con.execute("SELECT word_id FROM words WHERE lang = ?", (lang,))}
    old = [pid for (pid,) in con.execute("SELECT puzzle_id FROM puzzles WHERE lang = ?", (lang,))]
    for table in ("puzzle_bonus_words", "puzzle_words"):
        con.executemany(f"DELETE FROM {table} WHERE puzzle_id = ?", [(p,) for p in old])
    con.execute("DELETE FROM puzzles WHERE lang = ?", (lang,))
    written, skipped = 0, []
    for p in puzzles:
        if any(sense_ok.get(w["sense_id"]) != w["answer"] for w in p["words"]):
            skipped.append(p["puzzle_id"])
            continue
        con.execute("INSERT INTO puzzles (puzzle_id, lang, cefr, wheel, rows, cols, quality) VALUES (?,?,?,?,?,?,?)",
                    (p["puzzle_id"], lang, p["cefr"], p["wheel"], p["rows"], p["cols"], p["quality"]))
        con.executemany(
            "INSERT INTO puzzle_words (puzzle_id, sense_id, answer, row, col, direction, level_role) VALUES (?,?,?,?,?,?,?)",
            [(p["puzzle_id"], w["sense_id"], w["answer"], w["row"], w["col"], w["direction"], w["level_role"])
             for w in p["words"]])
        con.executemany("INSERT INTO puzzle_bonus_words (puzzle_id, word_id) VALUES (?,?)",
                        [(p["puzzle_id"], wid) for wid in p["bonus_word_ids"] if wid in word_ids])
        written += 1
    return {"written": written, "skipped": skipped}
