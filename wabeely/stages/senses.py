"""Stage 2: sense inventory — "propose, merge, vote" — per WRITTEN WORD (v2 design).

The unit is a word (lang + lemma) with all its parts of speech; every sense
carries its own POS. Near-duplicates across POS (right: "sağ" as adjective and
noun) are one sense. Every approved sense gets a concept row.

2a  both models independently propose <= max_senses_per_word learner-relevant senses
2b  Python merges the two lists (key/gloss similarity); one merge call only when
    the match is ambiguous
2c  both models independently vote on every candidate: keep, cefr, game_eligible
    rules: keep agree -> done, disagree -> arbiter; cefr equal -> done,
    1 level apart -> lower + cefr_disputed, 2+ -> arbiter; > max senses -> keep
    the most common. Arbiter not confident -> review_queue.
POS of a merged group: equal in both proposals -> that; otherwise the POS that comes
first in the word's source list (lowest source CEFR). The merge call returns a POS.

2c+ translation fingerprint (v4/v5, 2026-10-11): every proposed sense carries its
equivalent in the probe languages (config senses.fingerprint_langs). AFTER voting,
the CODE merges approved candidates of the same word whose fingerprints share a
word in >= fingerprint_min_shared languages (always including the native languages,
senses.fingerprint_required, pilot 5), keeping the most common one
(needle: iğne/Nadel/aguja/aiguille twice -> one sense; chicken bird/meat: tavuk
twice but Huhn/Hähnchen, gallina/pollo, poule/poulet -> stays two). Merging after
the vote matters: pilot 4 merged before voting, the kept candidate was then
dropped and "derby" lost all its senses. Absorbed candidates keep their votes and
get status 'merged'.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

from wabeely import prompt_vars
from wabeely.cefr import level_diff, level_index
from wabeely.stages.common import StageContext, add_review, lang_name, now, record_comparison

STAGE = "senses"
HIGH_SIM = 0.5
LOW_SIM = 0.2
_STOP = {"a", "an", "the", "of", "to", "in", "on", "for", "or", "and", "with", "that", "which", "something",
         "someone", "somebody", "used", "by", "from", "is", "are", "as", "at", "be", "it", "its", "you", "your",
         "person", "thing", "things", "when", "very", "not"}


# ---------------------------------------------------------------- 2b merge (pure)
def _toks(text: str) -> set[str]:
    return {t for t in re.split(r"[^a-z]+", text.lower()) if t and t not in _STOP}


def _jac(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def sense_similarity(x: dict, y: dict) -> float:
    if x["sense_key"].strip().lower() == y["sense_key"].strip().lower():
        return 1.0
    return max(_jac(_toks(x["sense_key"]), _toks(y["sense_key"])), _jac(_toks(x["gloss"]), _toks(y["gloss"])))


@dataclass
class MergeResult:
    groups: list[dict]
    ambiguous: bool
    fully_matched: bool
    sims: list[tuple[str, str, float]] = field(default_factory=list)


def _unique_keys(groups: list[dict]) -> list[dict]:
    seen: dict[str, int] = {}
    for g in groups:
        k = re.sub(r"[^a-z0-9_]+", "_", g["sense_key"].strip().lower()).strip("_") or "sense"
        if k in seen:
            seen[k] += 1
            k = f"{k}_{seen[k]}"
        else:
            seen[k] = 1
        g["sense_key"] = k
    return groups


def _pick_pos(pa: str, pb: str, pos_order: list[str] | None) -> str:
    if pa == pb or not pos_order:
        return pa
    rank = {p: i for i, p in enumerate(pos_order)}
    return min((pa, pb), key=lambda p: (rank.get(p, 99), p))


def merge_sense_lists(a: list[dict], b: list[dict], pos_order: list[str] | None = None) -> MergeResult:
    pairs = sorted(
        ((sense_similarity(x, y), i, j) for i, x in enumerate(a) for j, y in enumerate(b)),
        key=lambda t: (-t[0], t[1], t[2]),
    )
    used_a: set[int] = set()
    used_b: set[int] = set()
    groups: list[dict] = []
    ambiguous = False
    for s, i, j in pairs:
        if s < HIGH_SIM:
            break
        if i in used_a or j in used_b:
            ambiguous = True  # competing strong match
            continue
        used_a.add(i)
        used_b.add(j)
        groups.append({"sense_key": a[i]["sense_key"], "gloss": a[i]["gloss"],
                       "pos": _pick_pos(a[i].get("pos", ""), b[j].get("pos", ""), pos_order),
                       "a_keys": [a[i]["sense_key"]], "b_keys": [b[j]["sense_key"]], "origin": "both", "_order": i})
    for s, i, j in pairs:
        if LOW_SIM <= s < HIGH_SIM and i not in used_a and j not in used_b:
            ambiguous = True
    for i, x in enumerate(a):
        if i not in used_a:
            groups.append({"sense_key": x["sense_key"], "gloss": x["gloss"], "pos": x.get("pos", ""),
                           "a_keys": [x["sense_key"]], "b_keys": [], "origin": "a_only", "_order": i})
    for j, y in enumerate(b):
        if j not in used_b:
            groups.append({"sense_key": y["sense_key"], "gloss": y["gloss"], "pos": y.get("pos", ""),
                           "a_keys": [], "b_keys": [y["sense_key"]], "origin": "b_only", "_order": 10 + j})
    groups.sort(key=lambda g: g.pop("_order"))
    fully = len(a) == len(b) == len(used_a)
    sims = [(a[i]["sense_key"], b[j]["sense_key"], round(s, 2)) for s, i, j in pairs]
    return MergeResult(_unique_keys(groups), ambiguous, fully, sims)


def apply_merge_call(a: list[dict], b: list[dict], out: dict, pos_order: list[str] | None = None) -> list[dict] | None:
    """Validate the merge model's grouping: every key exactly once. None if invalid.
    The group's POS must be one of the word's POS; otherwise it is taken from the members."""
    ka = [x["sense_key"] for x in a]
    kb = [y["sense_key"] for y in b]
    got_a = [k for g in out["groups"] for k in g["a_keys"]]
    got_b = [k for g in out["groups"] for k in g["b_keys"]]
    if sorted(got_a) != sorted(ka) or sorted(got_b) != sorted(kb):
        return None
    pos_of = {("a", x["sense_key"]): x.get("pos", "") for x in a}
    pos_of.update({("b", y["sense_key"]): y.get("pos", "") for y in b})
    groups = []
    for g in out["groups"]:
        if not g["a_keys"] and not g["b_keys"]:
            continue
        origin = "both" if g["a_keys"] and g["b_keys"] else ("a_only" if g["a_keys"] else "b_only")
        pos = (g.get("pos") or "").strip().lower()
        if pos_order and pos not in pos_order:
            members = [pos_of[("a", k)] for k in g["a_keys"]] + [pos_of[("b", k)] for k in g["b_keys"]]
            pos = min(members, key=lambda p: (pos_order.index(p) if p in pos_order else 99, p)) if members else ""
        groups.append({"sense_key": g["sense_key"], "gloss": g["gloss"], "pos": pos, "a_keys": g["a_keys"],
                       "b_keys": g["b_keys"], "origin": "merge_call:" + origin})
    return _unique_keys(groups)


# ---------------------------------------------------------------- 2b+ fingerprint merge (pure)
_ARTICLES = {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "el", "la", "los", "las", "un", "una",
             "unos", "unas", "le", "les", "l", "d", "du", "il", "lo", "gli", "the", "a", "an", "to"}
_TR_LOWER = {"I": "ı", "İ": "i"}


def fp_norm(word: str, lang: str) -> str:
    """Comparison key for a fingerprint word: NFC, language-aware lower case,
    punctuation dropped, a leading article dropped ('die Nadel' -> 'nadel')."""
    t = unicodedata.normalize("NFC", (word or "").strip())
    if lang == "tr":
        t = "".join(_TR_LOWER.get(ch, ch.lower()) for ch in t)
    else:
        t = t.lower()
    parts = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE).split()
    if len(parts) > 1 and parts[0] in _ARTICLES:
        parts = parts[1:]
    return " ".join(parts)


def sense_fingerprint(x: dict, langs: list[str]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {l: set() for l in langs}
    for item in x.get("fingerprint") or []:
        lang = (item.get("lang") or "").strip().lower()
        key = fp_norm(item.get("word") or "", lang)
        if lang in out and key:
            out[lang].add(key)
    return out


def group_fingerprint(g: dict, list_a: list[dict], list_b: list[dict], langs: list[str]) -> dict[str, set[str]]:
    by_a = {x["sense_key"]: x for x in list_a}
    by_b = {y["sense_key"]: y for y in list_b}
    out: dict[str, set[str]] = {l: set() for l in langs}
    for k in g.get("a_keys", []):
        for l, ws in sense_fingerprint(by_a.get(k, {}), langs).items():
            out[l] |= ws
    for k in g.get("b_keys", []):
        for l, ws in sense_fingerprint(by_b.get(k, {}), langs).items():
            out[l] |= ws
    return out


def shared_langs(f1: dict[str, set[str]], f2: dict[str, set[str]], langs: list[str]) -> list[str]:
    return [l for l in langs if f1.get(l) and f2.get(l) and f1[l] & f2[l]]


def merge_by_fingerprint(groups: list[dict], fps: list[dict[str, set[str]]], langs: list[str],
                         min_shared: int, required: list[str] | None = None) -> tuple[list[dict], list[dict]]:
    """Absorb a later candidate into an earlier one (earlier = more common) when their
    fingerprints share a word in >= min_shared languages, including every language in
    `required` (the native languages we ship: free 'müsait' vs 'özgür' stays two senses
    although de/es/fr say frei/libre/libre for both). Returns (kept, absorbed);
    kept groups get 'fingerprint' (lang -> sorted list), absorbed ones 'merged_into'."""
    required = [l for l in (required or []) if l in langs]
    groups = [dict(g) for g in groups]
    fps = [{l: set(v) for l, v in f.items()} for f in fps]
    alive = [True] * len(groups)
    absorbed: list[dict] = []
    changed = True
    while changed:
        changed = False
        for i in range(len(groups)):
            if not alive[i]:
                continue
            for j in range(i + 1, len(groups)):
                if not alive[j]:
                    continue
                common = shared_langs(fps[i], fps[j], langs)
                if len(common) >= min_shared and all(l in common for l in required):
                    alive[j] = False
                    changed = True
                    gi, gj = groups[i], groups[j]
                    gi["a_keys"] = list(gi.get("a_keys", [])) + [k for k in gj.get("a_keys", []) if k not in gi.get("a_keys", [])]
                    gi["b_keys"] = list(gi.get("b_keys", [])) + [k for k in gj.get("b_keys", []) if k not in gi.get("b_keys", [])]
                    for l in langs:
                        fps[i][l] |= fps[j].get(l, set())
                    absorbed.append({**gj, "merged_into": gi["sense_key"], "shared_langs": common,
                                     "fingerprint": {l: sorted(fps[j].get(l, set())) for l in langs}})
    kept = []
    for g, f, ok in zip(groups, fps, alive):
        if ok:
            kept.append({**g, "fingerprint": {l: sorted(f.get(l, set())) for l in langs}})
    return kept, absorbed


def cap_order(r: dict) -> tuple:
    """Sort key for limits.max_senses_per_word: commonness, then CEFR level (lower first)."""
    lv = level_index(r["cefr"]) if r.get("cefr") else 99
    return (r["commonness"], lv)


# ---------------------------------------------------------------- 2c decision (pure)
@dataclass
class Decision:
    keep: bool | None           # None => needs arbiter
    cefr: str | None
    cefr_disputed: bool
    game_eligible: bool | None
    needs_arbiter: bool
    disagreement: list[str]


def decide(vote_a: dict | None, vote_b: dict | None, scope: list[str]) -> Decision:
    if vote_a is None or vote_b is None:
        return Decision(None, None, False, None, True, ["missing vote"])
    dis: list[str] = []
    if vote_a["keep"] != vote_b["keep"]:
        dis.append(f"keep: A={vote_a['keep']} B={vote_b['keep']}")
        return Decision(None, None, False, None, True, dis)
    if not vote_a["keep"]:
        return Decision(False, None, False, False, False, [])
    ca, cb = vote_a["cefr"], vote_b["cefr"]
    diff = abs(level_diff(ca, cb))
    if diff >= 2:
        dis.append(f"cefr: A={ca} B={cb}")
        return Decision(True, None, False, None, True, dis)
    cefr = min(ca, cb, key=level_index)
    ge = bool(vote_a["game_eligible"] and vote_b["game_eligible"])  # conservative on disagreement
    return Decision(True, cefr, diff == 1, ge, False, [])


# ---------------------------------------------------------------- runner
def pos_list_of(word) -> list[dict]:
    return json.loads(word["pos_list"])


def fingerprint_langs(ctx: StageContext) -> list[str]:
    return [str(l) for l in ctx.cfg.raw.get("senses", {}).get("fingerprint_langs", ["tr", "de", "es", "fr"])]


def _vars(ctx: StageContext, word) -> dict:
    pl = pos_list_of(word)
    return {**prompt_vars.target_vars(ctx.target, fingerprint_langs(ctx)),
            "target_lang_name": lang_name(ctx.target.code), "lemma": word["lemma"],
            "pos_list": ", ".join(f"{p['pos']} ({p['source_cefr']})" for p in pl),
            "pos_rule": prompt_vars.pos_rule(pl)}


def max_senses_per_word(ctx: StageContext) -> int:
    lim = ctx.cfg.raw["limits"]
    return int(lim.get("max_senses_per_word", lim.get("max_senses_per_lexeme", 3)))


def clean_proposals(ctx: StageContext, senses: list[dict], allowed: list[str], max_senses: int) -> list[dict]:
    """Keep senses whose POS is one of the word's POS (normalised); cap the count."""
    out = []
    for x in senses:
        pos = (x.get("pos") or "").strip().lower()
        if pos not in allowed:
            pos = ctx.target.normalize_pos(pos) or pos
        if pos in allowed:
            out.append({**x, "pos": pos})
    return out[:max_senses]


def concept_key(lang: str, lemma: str, sense_key: str) -> str:
    return f"{lang}.{lemma}.{sense_key}"


def insert_approved_sense(conn, word, candidate_id: int, sense_key: str, pos: str, gloss: str, cefr: str,
                          cefr_disputed: bool, game_eligible: bool, commonness: float | None) -> int:
    """Approved sense + its concept (v1: one concept per sense) + pending content status.
    Caller holds the lock / transaction. Returns sense_id."""
    ck = concept_key(word["lang"], word["lemma"], sense_key)
    conn.execute("INSERT OR IGNORE INTO concepts(concept_key, gloss_en, created_at) VALUES (?,?,?)", (ck, gloss, now()))
    concept_id = conn.execute("SELECT concept_id FROM concepts WHERE concept_key=?", (ck,)).fetchone()[0]
    lex = conn.execute("SELECT lexeme_id FROM lexemes WHERE word_id=? AND pos=?", (word["word_id"], pos)).fetchone()
    sid = conn.execute(
        """INSERT INTO senses(word_id, lexeme_id, candidate_id, sense_key, pos, gloss, cefr, cefr_disputed,
             game_eligible, commonness, concept_id)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (word["word_id"], lex[0] if lex else None, candidate_id, sense_key, pos, gloss, cefr, int(bool(cefr_disputed)),
         int(bool(game_eligible)), commonness, concept_id),
    ).lastrowid
    conn.execute(
        """INSERT INTO stage_status(entity, entity_id, stage, status, updated_at) VALUES ('sense', ?, 'content', 'pending', ?)
           ON CONFLICT(entity, entity_id, stage) DO UPDATE SET status='pending', error=NULL, updated_at=excluded.updated_at""",
        (sid, now()))
    return sid


def process_word(ctx: StageContext, word) -> str:
    """Runs 2a–2c for one written word and writes the result atomically. Returns status."""
    A, B = ctx.pair
    wid = word["word_id"]
    base = _vars(ctx, word)
    pos_order = prompt_vars.allowed_pos([p["pos"] for p in pos_list_of(word)])  # "unknown" → any shared POS
    call = lambda role, name, v: ctx.llm.call(role, name, v, stage=STAGE, entity="word", entity_id=wid)  # noqa: E731
    scope = ctx.cfg.cefr_levels
    max_senses = max_senses_per_word(ctx)

    # words with no lexical equivalent in the native languages (articles): no AI calls
    if word["lemma"].lower() in ctx.target.content_skip:
        with ctx.lock, ctx.conn:
            ctx.conn.execute("DELETE FROM senses WHERE word_id=?", (wid,))
            ctx.conn.execute("DELETE FROM sense_candidates WHERE word_id=?", (wid,))
            ctx.set_status("word", wid, STAGE, "unsuitable",
                           "content_skip: grammatical word without a lexical equivalent", conn=ctx.conn)
        return "unsuitable"

    # 2a ---------------------------------------------------------------
    pv = {**base, "max_senses": str(max_senses)}
    pa = call(A, "senses_propose", pv)
    pb = call(B, "senses_propose", pv)
    list_a = [] if pa["unsuitable"] else clean_proposals(ctx, pa["senses"], pos_order, max_senses)
    list_b = [] if pb["unsuitable"] else clean_proposals(ctx, pb["senses"], pos_order, max_senses)

    comparisons: list[tuple] = [("senses_unsuitable", "word", wid, pa["unsuitable"] == pb["unsuitable"],
                                 {"a": pa["unsuitable_reason"], "b": pb["unsuitable_reason"]})]
    if pa["unsuitable"] and pb["unsuitable"]:
        with ctx.lock, ctx.conn:
            for c in comparisons:
                record_comparison(ctx.conn, *c)
            ctx.set_status("word", wid, STAGE, "unsuitable", pa["unsuitable_reason"], conn=ctx.conn)
        return "unsuitable"

    # 2b ---------------------------------------------------------------
    m = merge_sense_lists(list_a, list_b, pos_order)
    groups = m.groups
    if m.ambiguous and list_a and list_b:
        out = call(ctx.merge_role, "senses_merge", {**base, "list_a": list_a, "list_b": list_b})
        merged = apply_merge_call(list_a, list_b, out, pos_order)
        if merged is not None:
            groups = merged
    comparisons.append(("senses_propose", "word", wid, m.fully_matched,
                        {"a": [f"{s['sense_key']}/{s['pos']}" for s in list_a],
                         "b": [f"{s['sense_key']}/{s['pos']}" for s in list_b]}))

    # fingerprints (shown to the voters; used for the dedupe after the vote) --
    scfg = ctx.cfg.raw.get("senses", {})
    fp_langs = fingerprint_langs(ctx)
    min_shared = int(scfg.get("fingerprint_min_shared", 3))
    fp_required = [str(l) for l in scfg.get("fingerprint_required", ctx.cfg.native_langs)]
    fps = [group_fingerprint(g, list_a, list_b, fp_langs) for g in groups]
    groups = [{**g, "fingerprint": {l: sorted(f.get(l, set())) for l in fp_langs}} for g, f in zip(groups, fps)]

    # 2c ---------------------------------------------------------------
    candidates = [{"sense_key": g["sense_key"], "pos": g["pos"], "gloss": g["gloss"],
                   "fingerprint": g["fingerprint"]} for g in groups]
    results = []
    if candidates:
        va = call(A, "senses_vote", {**base, "candidates": candidates})
        vb = call(B, "senses_vote", {**base, "candidates": candidates})
        by_a = {v["sense_key"]: v for v in va["votes"]}
        by_b = {v["sense_key"]: v for v in vb["votes"]}
        for g in groups:
            k = g["sense_key"]
            a, b = by_a.get(k), by_b.get(k)
            d = decide(a, b, scope)
            arb = None
            status, decided_by = None, "agreement"
            keep, cefr, disputed, ge = d.keep, d.cefr, d.cefr_disputed, d.game_eligible
            if d.needs_arbiter:
                others = [c for c in candidates if c["sense_key"] != k]
                arb = ctx.llm.call("arbiter", "senses_arbiter", {
                    **base, "pos": g["pos"], "sense_key": k, "gloss": g["gloss"], "other_senses": others,
                    "vote_a": a, "vote_b": b, "disagreement": "; ".join(d.disagreement)},
                    stage=STAGE, entity="word", entity_id=wid)
                keep, cefr, ge, disputed = arb["keep"], arb["cefr"], arb["game_eligible"], False
                decided_by = "arbiter"
                if not arb["confident"]:
                    status, decided_by = "review", "review"
            if status is None:
                if not keep:
                    status = "dropped"
                elif cefr not in scope:
                    status, decided_by = "dropped", "rule:level_out_of_scope"
                else:
                    status = "approved"
            if not word["game_length_ok"]:
                ge = False
            ranks = [v["commonness_rank"] for v in (a, b) if v]
            results.append({
                **g, "vote_a": a, "vote_b": b, "arbiter": arb, "keep": keep, "cefr": cefr,
                "cefr_disputed": disputed, "game_eligible": ge, "status": status, "decided_by": decided_by,
                "commonness": sum(ranks) / len(ranks) if ranks else 99.0, "disagreement": d.disagreement,
            })
            if a and b:
                comparisons.append(("senses_keep", "candidate", None, a["keep"] == b["keep"], k))
                if a["keep"] and b["keep"]:
                    comparisons.append(("senses_cefr", "candidate", None, a["cefr"] == b["cefr"], k))
                    comparisons.append(("senses_cefr_near", "candidate", None,
                                        abs(level_diff(a["cefr"], b["cefr"])) <= 1, k))
                    comparisons.append(("senses_game", "candidate", None,
                                        a["game_eligible"] == b["game_eligible"], k))

    # 2c+ translation fingerprint dedupe among approved candidates (most common first)
    appr = sorted([i for i, r in enumerate(results) if r["status"] == "approved"],
                  key=lambda i: (results[i]["commonness"], i))
    _, absorbed = merge_by_fingerprint([results[i] for i in appr], [fps[i] for i in appr], fp_langs, min_shared,
                                       fp_required)
    into = {a["sense_key"]: a["merged_into"] for a in absorbed}
    for r in results:
        if r["sense_key"] in into:
            r["status"], r["decided_by"], r["merged_into"] = "merged", "rule:fingerprint", into[r["sense_key"]]

    # > max senses: keep the most common; on a tie the lower CEFR level wins (pilot 5: right
    # 'exactly' A2 lost to 'suitable' B1 at the same commonness)
    approved = sorted([r for r in results if r["status"] == "approved"], key=cap_order)
    for r in approved[max_senses:]:
        r["status"], r["decided_by"] = "dropped", "rule:max_senses"

    # write atomically --------------------------------------------------
    any_review = any(r["status"] == "review" for r in results)
    n_approved = sum(r["status"] == "approved" for r in results)
    final = "review" if any_review else ("done" if n_approved else "no_senses")
    with ctx.lock, ctx.conn:
        conn = ctx.conn
        conn.execute("DELETE FROM senses WHERE word_id=?", (wid,))
        conn.execute("DELETE FROM sense_candidates WHERE word_id=?", (wid,))
        cand_ids: dict[str, int] = {}
        for r in results:
            cur = conn.execute(
                """INSERT INTO sense_candidates(word_id, sense_key, pos, gloss, origin, vote_a, vote_b, arbiter, keep,
                     cefr, cefr_disputed, game_eligible, commonness, decided_by, status, fingerprint, merged_into)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (wid, r["sense_key"], r["pos"], r["gloss"], r["origin"], json.dumps(r["vote_a"]), json.dumps(r["vote_b"]),
                 json.dumps(r["arbiter"]) if r["arbiter"] else None,
                 None if r["keep"] is None else int(r["keep"]), r["cefr"], int(bool(r["cefr_disputed"])),
                 None if r["game_eligible"] is None else int(bool(r["game_eligible"])), r["commonness"],
                 r["decided_by"], r["status"], json.dumps(r.get("fingerprint"), ensure_ascii=False),
                 r.get("merged_into")),
            )
            cand_ids[r["sense_key"]] = cur.lastrowid
            if r["status"] == "approved":
                insert_approved_sense(conn, word, cur.lastrowid, r["sense_key"], r["pos"], r["gloss"], r["cefr"],
                                      r["cefr_disputed"], r["game_eligible"], r["commonness"])
            elif r["status"] == "review":
                add_review(conn, "sense", "candidate", cur.lastrowid, {
                    "lemma": word["lemma"], "pos": r["pos"], "sense_key": r["sense_key"], "gloss": r["gloss"],
                    "vote_a": r["vote_a"], "vote_b": r["vote_b"], "arbiter": r["arbiter"]},
                    reason="arbiter not confident: " + "; ".join(r["disagreement"]))
        for stage, entity, eid, agreed, detail in comparisons:
            if entity == "candidate":
                eid = cand_ids.get(detail)
                if eid is None:
                    continue
            record_comparison(conn, stage, entity, eid, agreed, detail)
        ctx.set_status("word", wid, STAGE, final, conn=conn)
    return final
