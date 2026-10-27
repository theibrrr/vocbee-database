"""Deterministic puzzle validator.

Checks every hard rule from the brief:
  * wheel: 3–7 letters from the language alphabet; size == longest word
  * words: 3–7 letters, alphabet only, spellable from the wheel multiset
  * grid: in bounds, tight bounding box, letters agree at crossings, every
    horizontal/vertical run of >=2 letters is exactly one placed word, all
    words connected
  * senses: answer == the sense's lemma, sense is game-eligible, lemma is in
    the approved lemma pool (so inflected forms like EATS are rejected)
  * level mix: role matches CEFR distance, only neighbour levels, at most
    `max_upper_words` upper words, target share >= floor(n * target)
  * bonus: in pool, spellable from the wheel, not in the grid, no duplicates,
    and (optionally) complete = every such pool lemma is listed

Returns a list of Issue; an empty list means the puzzle is valid."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from wabeely.cefr import ALL_LEVELS, level_diff, normalize_level
from wabeely.lang import LanguageProfile
from wabeely.puzzle.model import (
    ACROSS,
    DIRECTIONS,
    DOWN,
    ROLE_LOWER,
    ROLE_TARGET,
    ROLE_UPPER,
    ROLES,
    Puzzle,
)


@dataclass(frozen=True)
class Issue:
    code: str
    message: str

    def __str__(self) -> str:  # pragma: no cover - convenience
        return f"[{self.code}] {self.message}"


@dataclass(frozen=True)
class SenseInfo:
    sense_id: int
    lexeme_id: int
    lemma: str
    cefr: str
    game_eligible: bool = True
    sense_key: str | None = None


@dataclass
class ValidationContext:
    lang: LanguageProfile
    min_len: int = 3
    max_len: int = 7
    levels: list[str] = field(default_factory=lambda: ["A1", "A2", "B1", "B2", "C1"])
    level_mix: dict = field(default_factory=lambda: {"target": 0.75, "neighbor": 0.25, "max_upper_words": 1})
    # sense_id -> SenseInfo (approved senses). None = skip sense checks.
    senses: dict[int, SenseInfo] | None = None
    # approved, game-eligible lemma pool: lemma -> lexeme_id. None = skip pool checks.
    pool: dict[str, int] | None = None
    require_complete_bonus: bool = True


def _fits_wheel(word: str, wheel: Counter) -> bool:
    return not (Counter(word) - wheel)


def validate_puzzle(p: Puzzle, ctx: ValidationContext) -> list[Issue]:
    issues: list[Issue] = []
    add = lambda code, msg: issues.append(Issue(code, msg))  # noqa: E731
    lang = ctx.lang

    # ---------------------------------------------------------------- wheel
    wheel_s = lang.lower(p.wheel)
    wheel = Counter(wheel_s)
    if not lang.only_alphabet(wheel_s):
        add("wheel_charset", f"wheel {p.wheel!r} has characters outside the alphabet")
    if not (ctx.min_len <= len(wheel_s) <= ctx.max_len):
        add("wheel_length", f"wheel has {len(wheel_s)} letters, allowed {ctx.min_len}-{ctx.max_len}")

    if not p.words:
        add("no_words", "puzzle has no words")
        return issues

    # ---------------------------------------------------------------- words
    answers = [lang.lower(w.answer) for w in p.words]
    longest = max(len(a) for a in answers)
    if len(wheel_s) != longest:
        add("wheel_size_mismatch", f"wheel size {len(wheel_s)} != longest word length {longest}")

    for a, n in Counter(answers).items():
        if n > 1:
            add("duplicate_answer", f"{a!r} appears {n} times")

    for w, a in zip(p.words, answers):
        if w.direction not in DIRECTIONS:
            add("bad_direction", f"{a!r}: direction {w.direction!r}")
        if not lang.only_alphabet(a):
            add("word_charset", f"{a!r} has characters outside the alphabet")
        if not (ctx.min_len <= len(a) <= ctx.max_len):
            add("word_length", f"{a!r} has {len(a)} letters, allowed {ctx.min_len}-{ctx.max_len}")
        if not _fits_wheel(a, wheel):
            add("word_not_in_wheel", f"{a!r} cannot be spelled from wheel {p.wheel!r}")

    # ---------------------------------------------------------------- grid
    cells: dict[tuple[int, int], str] = {}
    owners: dict[tuple[int, int], list[int]] = {}
    for i, (w, a) in enumerate(zip(p.words, answers)):
        if w.direction not in DIRECTIONS:
            continue
        dr, dc = (0, 1) if w.direction == ACROSS else (1, 0)
        for k, ch in enumerate(a):
            r, c = w.row + k * dr, w.col + k * dc
            if not (0 <= r < p.rows and 0 <= c < p.cols):
                add("out_of_bounds", f"{a!r} leaves the {p.rows}x{p.cols} grid at ({r},{c})")
                break
            prev = cells.get((r, c))
            if prev is not None and prev != ch:
                add("letter_conflict", f"cell ({r},{c}): {prev!r} vs {ch!r} from {a!r}")
            cells.setdefault((r, c), ch)
            owners.setdefault((r, c), []).append(i)

    if cells:
        used_rows = {r for r, _ in cells}
        used_cols = {c for _, c in cells}
        if used_rows != set(range(p.rows)) or used_cols != set(range(p.cols)):
            add("grid_not_tight", f"grid {p.rows}x{p.cols} has empty rows/columns")

    placed = {(w.row, w.col, w.direction): a for w, a in zip(p.words, answers)}
    for direction, (dr, dc) in ((ACROSS, (0, 1)), (DOWN, (1, 0))):
        for (r, c) in sorted(cells):
            if (r - dr, c - dc) in cells:
                continue  # not the start of a run
            run = []
            rr, cc = r, c
            while (rr, cc) in cells:
                run.append(cells[(rr, cc)])
                rr, cc = rr + dr, cc + dc
            if len(run) < 2:
                continue
            text = "".join(run)
            if placed.get((r, c, direction)) != text:
                add("invalid_run", f"{direction} run {text!r} at ({r},{c}) is not a puzzle word")
        # a placed word must itself be a whole run (covered above) — nothing else to do

    # connectivity: words linked through shared cells
    n = len(p.words)
    adj: dict[int, set[int]] = {i: set() for i in range(n)}
    for idxs in owners.values():
        for i in idxs:
            adj[i].update(j for j in idxs if j != i)
    seen, stack = {0}, [0]
    while stack:
        for j in adj[stack.pop()]:
            if j not in seen:
                seen.add(j)
                stack.append(j)
    if len(seen) != n:
        lost = sorted(answers[i] for i in range(n) if i not in seen)
        add("disconnected", f"words not connected to the rest: {lost}")

    # ---------------------------------------------------------------- senses & pool
    word_levels: list[str | None] = []
    if ctx.senses is not None:
        for w, a in zip(p.words, answers):
            s = ctx.senses.get(w.sense_id) if w.sense_id is not None else None
            if s is None:
                add("unknown_sense", f"{a!r}: sense_id {w.sense_id} is not an approved sense")
                word_levels.append(normalize_level(w.cefr))
                continue
            if lang.lower(s.lemma) != a:
                add("sense_lemma_mismatch", f"{a!r}: sense {s.sense_id} belongs to lemma {s.lemma!r}")
            if not s.game_eligible:
                add("sense_not_game_eligible", f"{a!r}: sense {s.sense_id} is not game-eligible")
            word_levels.append(s.cefr)
        sense_ids = [w.sense_id for w in p.words if w.sense_id is not None]
        for sid, k in Counter(sense_ids).items():
            if k > 1:
                add("duplicate_sense", f"sense {sid} used {k} times")
    else:
        word_levels = [normalize_level(w.cefr) for w in p.words]

    if ctx.pool is not None:
        for a in answers:
            if a not in ctx.pool:
                add("not_in_pool", f"{a!r} is not an approved lemma (inflected forms are not allowed)")

    # ---------------------------------------------------------------- level mix
    puzzle_level = normalize_level(p.cefr)
    if puzzle_level is None or puzzle_level not in ctx.levels:
        add("puzzle_level", f"puzzle CEFR {p.cefr!r} is not a configured level")
    else:
        counts = Counter()
        for w, a, lv in zip(p.words, answers, word_levels):
            if w.level_role not in ROLES:
                add("bad_role", f"{a!r}: level_role {w.level_role!r}")
                continue
            counts[w.level_role] += 1
            if lv is None:
                add("missing_level", f"{a!r}: CEFR level unknown")
                continue
            if lv not in ctx.levels:
                add("level_out_of_scope", f"{a!r}: {lv} is not a configured level")
            d = level_diff(lv, puzzle_level)
            expected = {0: ROLE_TARGET, -1: ROLE_LOWER, 1: ROLE_UPPER}.get(d)
            if expected is None:
                add("level_not_neighbor", f"{a!r}: {lv} is not {puzzle_level} or a neighbouring level")
            elif expected != w.level_role:
                add("role_mismatch", f"{a!r}: {lv} in a {puzzle_level} puzzle must be {expected!r}, got {w.level_role!r}")
        max_upper = int(ctx.level_mix.get("max_upper_words", 1))
        if counts[ROLE_UPPER] > max_upper:
            add("too_many_upper", f"{counts[ROLE_UPPER]} upper-level words, max {max_upper}")
        min_target = math.floor(n * float(ctx.level_mix.get("target", 0.75)) + 1e-9)
        if counts[ROLE_TARGET] < min_target:
            add("target_share_too_low", f"{counts[ROLE_TARGET]}/{n} target-level words, need >= {min_target}")

    # ---------------------------------------------------------------- bonus
    grid_words = set(answers)
    bonus = [lang.lower(b.word) for b in p.bonus_words]
    for b, k in Counter(bonus).items():
        if k > 1:
            add("duplicate_bonus", f"bonus {b!r} listed {k} times")
    for bw, b in zip(p.bonus_words, bonus):
        if not lang.only_alphabet(b) or not (ctx.min_len <= len(b) <= ctx.max_len):
            add("bonus_shape", f"bonus {b!r} breaks length/alphabet rules")
        if not _fits_wheel(b, wheel):
            add("bonus_not_in_wheel", f"bonus {b!r} cannot be spelled from wheel {p.wheel!r}")
        if b in grid_words:
            add("bonus_in_grid", f"bonus {b!r} is already a grid word")
        if ctx.pool is not None:
            if b not in ctx.pool:
                add("bonus_not_in_pool", f"bonus {b!r} is not an approved lemma")
            elif bw.lexeme_id is not None and ctx.pool[b] != bw.lexeme_id:
                add("bonus_lexeme_mismatch", f"bonus {b!r}: lexeme {bw.lexeme_id} != pool {ctx.pool[b]}")
    if ctx.pool is not None and ctx.require_complete_bonus:
        expected = {
            lemma for lemma in ctx.pool
            if ctx.min_len <= len(lemma) <= ctx.max_len and _fits_wheel(lemma, wheel) and lemma not in grid_words
        }
        missing = sorted(expected - set(bonus))
        if missing:
            add("bonus_incomplete", f"spellable pool lemmas missing from bonus: {missing}")

    return issues


def is_valid(p: Puzzle, ctx: ValidationContext) -> bool:
    return not validate_puzzle(p, ctx)


__all__ = ["Issue", "SenseInfo", "ValidationContext", "validate_puzzle", "is_valid", "ALL_LEVELS"]
