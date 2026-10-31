"""Replace affected frozen puzzles without touching unaffected progress IDs."""
from __future__ import annotations

from collections import Counter
from dataclasses import replace

from wabeely.puzzle.generate import (
    FUNCTION_POS, LANG_NO, LEVELS, build_level, check_puzzle, load_bonus_index,
    load_entries, roles_for,
)


def repair_frozen(con, lang: str, frozen: dict, rules: dict, natives: list[str],
                  blocklist: set[str], *, allow_shortfall: bool = False) -> tuple[dict, dict]:
    levels = list(rules)
    senses = {r[0]: r[1:] for r in con.execute(
        "SELECT s.sense_id,w.play_form,s.cefr,s.pos,s.game_eligible,s.status,w.lemma "
        "FROM senses s JOIN words w USING(word_id) WHERE w.lang=?", (lang,))}
    translated = {}
    for sid, native in con.execute(
        "SELECT t.sense_id,t.native_lang FROM translations t JOIN senses s USING(sense_id) "
        "JOIN words w USING(word_id) WHERE w.lang=? AND t.rank=1", (lang,)):
        translated.setdefault(sid, set()).add(native)
    words = {r[0]: r[1] for r in con.execute(
        "SELECT word_id,play_form FROM words WHERE lang=?", (lang,))}
    kept, affected = [], []
    retired_reasons = {}
    bonus_updates = {}
    for p in frozen["puzzles"]:
        problems = check_puzzle(p, rules[p["cefr"]])
        roles = roles_for(p["cefr"], levels)
        for w in p["words"]:
            info = senses.get(w["sense_id"])
            if info is None:
                problems.append("missing sense")
                continue
            pf, cefr, pos, eligible, status, lemma = info
            if pf != w["answer"] or not eligible or status != "active":
                problems.append("inactive, ineligible or changed answer")
            if pos in FUNCTION_POS or lemma.lower() in blocklist:
                problems.append("excluded grid word")
            if roles.get(cefr) != w["level_role"]:
                problems.append("stale level role")
            if not set(natives) <= translated.get(w["sense_id"], set()):
                problems.append("missing primary translation")
        grid_answers = {w["answer"] for w in p["words"]}
        valid_bonus, removed_bonus = [], []
        for wid in p["bonus_word_ids"]:
            pf = words.get(wid)
            if not pf or Counter(pf) - Counter(p["wheel"]) or pf in grid_answers or wid in valid_bonus:
                removed_bonus.append(wid)
            else:
                valid_bonus.append(wid)
        # A missing bonus does not invalidate the grid or its permanent progress
        # ID. Remove only that bonus reference rather than replacing the puzzle.
        candidate = {**p, "bonus_word_ids": valid_bonus} if removed_bonus else p
        if removed_bonus:
            bonus_updates[str(p["puzzle_id"])] = removed_bonus
        (affected if problems else kept).append(candidate)
        if problems:
            retired_reasons[str(p["puzzle_id"])] = sorted(set(problems))
    # If an old file already exceeds the repetition budget, retire the later
    # offending puzzle instead of reproducing the violation in a repair.
    usage = Counter()
    bounded = []
    for p in kept:
        if any(usage[p["cefr"], w["answer"]] >= rules[p["cefr"]].max_uses_per_level
               for w in p["words"]):
            affected.append(p)
            retired_reasons[str(p["puzzle_id"])] = ["word repetition budget exceeded"]
        else:
            bounded.append(p)
            usage.update((p["cefr"], w["answer"]) for w in p["words"])
    kept = bounded
    kept_ids = {str(p["puzzle_id"]) for p in kept}
    bonus_updates = {k: v for k, v in bonus_updates.items() if k in kept_ids}
    if not affected and not bonus_updates:
        return frozen, {"retired": [], "created": [], "preserved": len(kept)}
    entries = load_entries(con, lang, blocklist, natives)
    bonus = load_bonus_index(con, lang, blocklist, min(r.min_word_len for r in rules.values()))
    retired = set(frozen.get("retired_puzzle_ids", [])) | {p["puzzle_id"] for p in affected}
    ever_used = retired | {p["puzzle_id"] for p in frozen["puzzles"]}
    replacements = []
    unfilled = {}
    for level in levels:
        count = sum(p["cefr"] == level for p in affected)
        if not count:
            continue
        same_level = [p for p in kept if p["cefr"] == level]
        # Greedy layouts may exhaust the remaining budgets in an unlucky order.
        # Retry placement/order seeds from scratch, retaining every frozen good
        # puzzle and exactly the same quotas and geometry constraints.
        generated = []
        for attempt in range(8):
            trial, _ = build_level(level, entries, levels,
                                   replace(rules[level], seed=rules[level].seed + attempt), lang, bonus,
                                   preserved=same_level, max_new=count)
            if len(trial) > len(generated):
                generated = trial
            if len(generated) == count:
                break
        if len(generated) != count:
            if not allow_shortfall:
                raise ValueError(f"{lang}/{level}: need {count} replacements, found {len(generated)}; nothing written")
            unfilled[level] = count - len(generated)
        base = LANG_NO[lang] * 1_000_000 + (LEVELS.index(level) + 1) * 10_000
        cursor = max([base] + [i for i in ever_used if base < i < base + 10_000])
        for p in generated:
            cursor += 1
            if cursor >= base + 10_000:
                raise ValueError(f"{lang}/{level}: permanent ID range exhausted")
            p["puzzle_id"] = cursor
            assert not check_puzzle(p, rules[level])
            replacements.append(p)
    result = {**frozen, "puzzles": sorted(kept + replacements, key=lambda p: p["puzzle_id"]),
              "retired_puzzle_ids": sorted(retired)}
    # Keep original generation stats as history, not as current repair counts.
    result["repair"] = {"retired": sorted(p["puzzle_id"] for p in affected),
                        "created": [p["puzzle_id"] for p in replacements], "preserved": len(kept),
                        "retired_reasons": retired_reasons,
                        "reason_counts": dict(Counter(r for rs in retired_reasons.values() for r in rs)),
                        "bonus_updates": bonus_updates,
                        "unfilled": unfilled}
    return result, result["repair"]
