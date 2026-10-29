"""Stage 3: content per approved sense.

Order (v6, pilot 5): definition + example first, then the translations, because the
end-of-puzzle summary shows the translation next to the example sentence: the
translators see that sentence (and the word's other senses) and the translation
must fit it (pilot 5: figure 'vücut şekli' next to "A tall figure stood at the door").

Translation (per native language): both models translate independently; equal
after language-aware normalisation -> approved. Otherwise each judges the other's
proposal; both acceptable -> the one both prefer becomes primary, the other an
alternative; else arbiter; arbiter unsure -> review_queue. Further alternatives are
only words BOTH translators proposed for the sense (primary or alternative); after an
arbiter decision, the arbiter's alternatives that at least one translator also proposed.

Definition + example: generator alternates by sha256(lemma:sense_key) parity, the other
model audits. v2 (2026-10-11): the definition is also the first hint, so words of
the same family are rejected deterministically (caller -> call); the example is
the cloze hint and the end-of-puzzle summary sentence (form_used is stored). Deterministic checks always run first (failures go straight back
to the generator with the problems as feedback). Audit fail -> one regeneration
with the audit feedback -> still failing -> arbiter -> still failing -> review.
"""

from __future__ import annotations

import hashlib
import json

from wabeely import checks, hints, prompt_vars
from wabeely.lang import load_language
from wabeely.stages.common import StageContext, add_review, lang_name, record_comparison
from wabeely.stages.senses import fingerprint_langs

STAGE = "content"


def generator_roles(ctx: StageContext, stable_key: str) -> tuple[str, str]:
    """Which model writes and which audits. Keyed by '<lemma>:<sense_key>' (not the
    autoincrement sense_id), so a --redo picks the same generator and hits the cache."""
    a, b = ctx.pair
    parity = hashlib.sha256(str(stable_key).encode()).digest()[-1] % 2
    return (a, b) if parity == 0 else (b, a)


MAX_ALT_WORDS = 3
MAX_ALTS = 3


def pick_primary(ta: str, tb: str, check_a: dict, check_b: dict) -> str | None:
    """Both translations acceptable. check_a is A's judgement of B's proposal (own=ta),
    check_b is B's judgement of A's (own=tb). Returns the primary, or None if each
    model prefers its own (-> arbiter). v1 checks have no 'better': fewer words wins."""
    score = {ta: 0, tb: 0}
    for check, own, other in ((check_a, ta, tb), (check_b, tb, ta)):
        better = check.get("better", "equal")
        if better == "own":
            score[own] += 1
        elif better == "proposed":
            score[other] += 1
    if score[ta] != score[tb]:
        return ta if score[ta] > score[tb] else tb
    if check_a.get("better") == "own" and check_b.get("better") == "own":
        return None
    return sorted([ta, tb], key=lambda t: (checks.word_count(t), t))[0]


def clean_alternatives(alts: list[str], primary: str, nat) -> list[str]:
    """Keep only short dictionary-style equivalents (no explanations), no duplicates or
    spelling variants of the primary or of each other, at most MAX_ALTS."""
    out: list[str] = []
    for a in alts:
        a = (a or "").strip()
        if not a or checks.check_translation(a, max_words=MAX_ALT_WORDS, lang=nat):
            continue
        if any(checks.spelling_variant(a, k, nat) for k in [primary] + out):   # also catches exact duplicates
            continue
        out.append(a)
    return out[:MAX_ALTS]


def shared_equivalents(ra: dict, rb: dict, nat) -> list[str]:
    """Words BOTH translators proposed for the sense (as translation or alternative), in A's order.
    This is the validation for an alternative: one model's list alone is not trusted."""
    def words(r: dict) -> list[str]:
        return [w.strip() for w in [r.get("translation", "")] + list(r.get("alternatives") or []) if w and w.strip()]
    b_keys = {checks.normalize_for_compare(w, nat) for w in words(rb)}
    return [w for w in words(ra) if checks.normalize_for_compare(w, nat) in b_keys]


def confirmed_by_translators(alts: list[str], ra: dict, rb: dict, nat) -> list[str]:
    """Arbiter alternatives that at least one translator also proposed (2 of 3 models agree).
    Pilot 7: the arbiter alone added the misspelling 'afedersin' (affedersin)."""
    def words(r: dict) -> list[str]:
        return [w for w in [r.get("translation", "")] + list(r.get("alternatives") or []) if w and w.strip()]
    known = {checks.normalize_for_compare(w, nat) for w in words(ra) + words(rb)}
    return [a for a in alts if checks.normalize_for_compare(a or "", nat) in known]


# ---------------------------------------------------------------- translation
def native_prompt_versions(ctx: StageContext, native: str) -> dict:
    """config targets.<t>.prompts_by_native (decision 65): English keeps translate.v3 for Turkish (cache and
    reviewed data), the new native languages use the parameterised v4/v5 prompts."""
    return dict((ctx.cfg.raw.get("prompts_by_native") or {}).get(native) or {})


def translate_sense(ctx: StageContext, s, base: dict, native: str) -> dict:
    """Returns {'primary', 'alternatives', 'decided_by', 'review': payload|None, 'agreed'}."""
    A, B = ctx.pair
    sid = s["sense_id"]
    nat = load_language(native, ctx.cfg.path("languages_dir"))
    v = {**base, **prompt_vars.native_vars(ctx.target, nat), "native_lang_name": lang_name(native)}
    pv = native_prompt_versions(ctx, native)
    call = lambda role, name, vv: ctx.llm.call(role, name, vv, stage=STAGE, entity="sense", entity_id=sid,  # noqa: E731
                                               version=pv.get(name))

    ra = call(A, "translate", v)
    rb = call(B, "translate", v)
    ta, tb = ra["translation"].strip(), rb["translation"].strip()
    shared = shared_equivalents(ra, rb, nat)
    ok_a = not checks.check_translation(ta, lang=nat)
    ok_b = not checks.check_translation(tb, lang=nat)
    same = ok_a and ok_b and checks.normalize_for_compare(ta, nat) == checks.normalize_for_compare(tb, nat)
    if same:
        return {"primary": ta, "alternatives": clean_alternatives(shared, ta, nat), "decided_by": "agreement",
                "review": None, "agreed": True, "accepted": True, "a": ta, "b": tb}

    ca = call(A, "translate_check", {**v, "own": ta, "proposed": tb}) if ok_b else {"acceptable": False, "reason": "invalid"}
    cb = call(B, "translate_check", {**v, "own": tb, "proposed": ta}) if ok_a else {"acceptable": False, "reason": "invalid"}
    accepted = bool(ca["acceptable"] and cb["acceptable"])
    if accepted:
        p = pick_primary(ta, tb, ca, cb)
        if p is not None:
            alt = clean_alternatives([tb if p == ta else ta] + shared, p, nat)
            return {"primary": p, "alternatives": alt, "decided_by": "cross_check", "review": None,
                    "agreed": False, "accepted": True, "a": ta, "b": tb}

    arb = ctx.llm.call("arbiter", "translate_arbiter", {
        **v, "a": ta, "b": tb, "checks": {"A_on_B": ca, "B_on_A": cb}}, stage=STAGE, entity="sense", entity_id=sid,
        version=pv.get("translate_arbiter"))
    primary = arb["primary"].strip()
    alts = clean_alternatives(confirmed_by_translators(arb["alternatives"], ra, rb, nat) + shared, primary, nat)
    review = None
    if not arb["confident"] or checks.check_translation(primary, max_words=4, lang=nat):
        review = {"a": ta, "b": tb, "checks": {"A_on_B": ca, "B_on_A": cb}, "arbiter": arb}
    return {"primary": primary, "alternatives": alts, "decided_by": "arbiter", "review": review, "agreed": False,
            "accepted": accepted, "a": ta, "b": tb}


# ---------------------------------------------------------------- definition + example
def _det_problems(ctx: StageContext, lemma: str, out: dict, others_def: list[str], others_ex: list[str],
                  pos: str = "") -> list[str]:
    lang = ctx.target.code
    p = checks.check_definition(out["definition"], lang=lang, lemma=lemma)
    p += checks.check_definition_form(out["definition"], pos=pos, profile=ctx.target)
    lo, hi = example_length(ctx)
    p += checks.check_example(out["example"], lang=lang, lemma=lemma, min_words=lo, max_words=hi)
    p += checks.check_spelling(out["definition"] + " " + out["example"], lang=ctx.target, lemma=lemma)
    p += checks.check_not_duplicate(out["definition"], others_def, "definition")
    p += checks.check_not_duplicate(out["example"], others_ex, "example")
    if checks.normalize_basic(out["definition"]) == checks.normalize_basic(out["example"]):
        p.append("definition and example must be different texts")
    p += gender_problems(ctx, out, pos)
    return p


def gender_hint(word) -> str:
    """Gender from the candidate list (Wikidata CC0 + article counts), stored by ingest in words.extra."""
    try:
        extra = json.loads(word["extra"] or "{}") if "extra" in word.keys() else {}
    except (TypeError, ValueError):
        extra = {}
    g = extra.get("gender") or ""
    return g if g in ("m", "f", "n") else ""


def example_length(ctx: StageContext) -> tuple[int, int]:
    return example_length_for(ctx.target)


def example_length_for(profile) -> tuple[int, int]:
    """languages/<target>.yaml → prompt.example_length ("4–10" for Turkish); 5–12 otherwise (English)."""
    raw = str((getattr(profile, "prompt", None) or {}).get("example_length") or "5–12")
    try:
        lo, hi = (int(x) for x in raw.replace("-", "–").split("–"))
        return lo, hi
    except ValueError:
        return 5, 12


def gender_problems(ctx: StageContext, out: dict, pos: str) -> list[str]:
    """decision 62: German/Spanish/French nouns need a gender (content_generate.v4). Older prompt versions have
    no gender field: nothing is checked then."""
    if "gender" not in out or not ctx.target.has_gender:
        return []
    g = out.get("gender") or ""
    allowed = {"m", "f", "n"} if ctx.target.code == "de" else {"m", "f"}
    if pos == "noun" and g not in allowed:
        return [f"gender must be one of {', '.join(sorted(allowed))} for this noun"]
    return []


def grammar_json(ctx: StageContext, out: dict, pos: str) -> str | None:
    g = out.get("gender") or ""
    if ctx.target.has_gender and pos == "noun" and g:
        return json.dumps({"gender": g})
    return None


def write_content(ctx: StageContext, s, base: dict, others_def: list[str], others_ex: list[str]) -> dict:
    sid = s["sense_id"]
    lemma = base["lemma"]
    gen, aud = generator_roles(ctx, f"{lemma}:{s['sense_key']}")
    det_retries = int(ctx.cfg.raw.get("content", {}).get("max_deterministic_retries", 2))
    call = lambda role, name, vv: ctx.llm.call(role, name, vv, stage=STAGE, entity="sense", entity_id=sid)  # noqa: E731
    attempt = [0]

    def generate(feedback: str) -> tuple[dict, list[str]]:
        out, probs = None, []
        for _ in range(1 + det_retries):
            attempt[0] += 1
            fb = f"(attempt {attempt[0]}) {feedback}" if feedback else ""
            out = call(gen, "content_generate", {**base, "feedback": fb})
            probs = _det_problems(ctx, lemma, out, others_def, others_ex, base["pos"])
            if not probs:
                return out, []
            feedback = "Fix: " + "; ".join(probs)
        return out, probs

    def audit(out: dict) -> dict:
        return call(aud, "content_audit", {**base, "definition": out["definition"], "example": out["example"],
                                            "gender": out.get("gender", "")})

    history = []
    out, probs = generate("")
    first_audit = None
    feedback = "; ".join(probs)
    if not probs:
        first_audit = audit(out)
        history.append({"gen": out, "audit": first_audit})
        if first_audit["passed"]:
            return {"out": out, "decided_by": "audit", "review": None, "first_pass": True, "generator": gen}
        out, probs = generate(first_audit["feedback"])
        feedback = "; ".join(probs)
        if not probs:
            a2 = audit(out)
            history.append({"gen": out, "audit": a2})
            if a2["passed"]:
                return {"out": out, "decided_by": "audit_retry", "review": None, "first_pass": False, "generator": gen}
            feedback = a2["feedback"]

    arb = ctx.llm.call("arbiter", "content_arbiter", {**base, "definition": out["definition"],
                       "example": out["example"], "gender": out.get("gender", ""),
                       "feedback": feedback or "deterministic checks failed"},
                       stage=STAGE, entity="sense", entity_id=sid)
    arb_out = {"definition": arb["definition"], "example": arb["example"], "form_used": arb["form_used"]}
    if "gender" in arb:
        arb_out["gender"] = arb["gender"]
    arb_probs = _det_problems(ctx, lemma, arb_out, others_def, others_ex, base["pos"])
    review = None
    if not (arb["accept"] and arb["confident"] and not arb_probs):
        review = {"history": history, "arbiter": arb, "deterministic_problems": arb_probs}
    return {"out": arb_out, "decided_by": "arbiter", "review": review,
            "first_pass": first_audit is not None and first_audit["passed"], "generator": gen}


# ---------------------------------------------------------------- runner
def process_word_senses(ctx: StageContext, word) -> dict[str, int]:
    """All pending senses of one written word, sequentially (duplicate checks need siblings)."""
    wid = word["word_id"]
    senses = ctx.q("SELECT * FROM senses WHERE word_id=? ORDER BY sense_id", (wid,))
    stats = {"done": 0, "review": 0}
    all_keys = [{"sense_key": x["sense_key"], "pos": x["pos"], "gloss": x["gloss"]} for x in senses]
    for s in senses:
        st = ctx.q("SELECT status FROM stage_status WHERE entity='sense' AND entity_id=? AND stage=?",
                   (s["sense_id"], STAGE))
        if st and st[0]["status"] in ("done", "review"):
            continue
        others_def = [r["text"] for r in ctx.q(
            "SELECT d.text FROM definitions d JOIN senses x ON x.sense_id=d.sense_id WHERE x.word_id=? AND x.sense_id!=? "
            "AND d.lang=?", (wid, s["sense_id"], ctx.target.code))]
        others_ex = [r["text"] for r in ctx.q(
            "SELECT e.text FROM examples e JOIN senses x ON x.sense_id=e.sense_id WHERE x.word_id=? AND x.sense_id!=? "
            "AND e.lang=?", (wid, s["sense_id"], ctx.target.code))]
        base = {**prompt_vars.target_vars(ctx.target, fingerprint_langs(ctx)),
                "target_lang_name": lang_name(ctx.target.code), "lemma": word["lemma"], "pos": s["pos"],
                "sense_key": s["sense_key"], "gloss": s["gloss"], "cefr": s["cefr"],
                "other_senses": [k for k in all_keys if k["sense_key"] != s["sense_key"]]}
        ct = write_content(ctx, s, base, others_def, others_ex)
        # translations see the final example sentence (summary popup = translation + example)
        tbase = {**base, "example": ct["out"]["example"]}
        tr = {n: translate_sense(ctx, s, tbase, n) for n in ctx.cfg.native_langs}
        status = "review" if ct["review"] or any(t["review"] for t in tr.values()) else "done"
        with ctx.lock, ctx.conn:
            conn = ctx.conn
            sid = s["sense_id"]
            # target texts only: the native ones (decision 90) stay and become stale through their fingerprint
            conn.execute("DELETE FROM definitions WHERE sense_id=? AND lang=?", (sid, ctx.target.code))
            conn.execute("DELETE FROM examples WHERE sense_id=? AND lang=?", (sid, ctx.target.code))
            conn.execute("DELETE FROM translations WHERE sense_id=?", (sid,))
            conn.execute("INSERT INTO definitions(sense_id, lang, text, decided_by) VALUES (?,?,?,?)",
                         (sid, ctx.target.code, ct["out"]["definition"], ct["decided_by"]))
            conn.execute("INSERT INTO examples(sense_id, lang, text, form_used, decided_by) VALUES (?,?,?,?,?)",
                         (sid, ctx.target.code, ct["out"]["example"], ct["out"].get("form_used"), ct["decided_by"]))
            payload_base = {"lemma": word["lemma"], "pos": s["pos"], "sense_key": s["sense_key"],
                            "gloss": s["gloss"], "cefr": s["cefr"]}
            span = hints.highlight_span(ct["out"]["example"], ctx.target.code, word["lemma"], ct["out"].get("form_used"))
            if span:
                conn.execute("UPDATE examples SET highlight_start=?, highlight_end=? WHERE sense_id=? AND lang=?",
                             (span[0], span[1], sid, ctx.target.code))
            if "gender" in ct["out"]:
                conn.execute("UPDATE senses SET grammar=? WHERE sense_id=?", (grammar_json(ctx, ct["out"], s["pos"]), sid))
                hint = gender_hint(word)
                g = ct["out"].get("gender") or ""
                if hint and s["pos"] == "noun" and ctx.target.has_gender:
                    record_comparison(conn, "gender_hint", "sense", sid, g == hint, {"model": g, "hint": hint})
                    if g != hint:   # Wikidata + article counts disagree with the model: Claude review decides
                        add_review(conn, "gender", "sense", sid, {**payload_base, "model": g, "hint": hint},
                                   reason="gender differs from Wikidata/article-count hint", lang=ctx.target.code)
            record_comparison(conn, "content_audit_first_pass", "sense", sid, ct["first_pass"], ct["generator"])
            if ct["review"]:
                add_review(conn, "content", "sense", sid, {**payload_base, **ct["review"],
                           "current": ct["out"]}, reason="content not settled by arbiter", lang=ctx.target.code)
            for native, t in tr.items():
                conn.execute("INSERT INTO translations(sense_id, lang, text, is_primary, decided_by) VALUES (?,?,?,?,?)",
                             (sid, native, t["primary"], 1, t["decided_by"]))
                for alt in t["alternatives"]:
                    conn.execute("INSERT OR IGNORE INTO translations(sense_id, lang, text, is_primary, decided_by) VALUES (?,?,?,?,?)",
                                 (sid, native, alt, 0, t["decided_by"]))
                record_comparison(conn, f"translation_{native}", "sense", sid, t["agreed"], {"a": t["a"], "b": t["b"]})
                record_comparison(conn, f"translation_accept_{native}", "sense", sid, t["accepted"],
                                  {"a": t["a"], "b": t["b"]})
                if t["review"]:
                    add_review(conn, "translation", "sense", sid, {**payload_base, **t["review"],
                               "current": t["primary"]}, reason="translation not settled by arbiter", lang=native)
            ctx.set_status("sense", sid, STAGE, status, conn=conn)
        stats[status] += 1
    return stats


# ---------------------------------------------------------------- decision 65: new native languages
def missing_natives(ctx: StageContext, sense_id: int) -> list[str]:
    have = {r[0] for r in ctx.q("SELECT DISTINCT lang FROM translations WHERE sense_id=? AND is_primary=1", (sense_id,))}
    return [n for n in ctx.cfg.native_langs if n not in have]


def add_missing_translations(ctx: StageContext, word) -> dict[str, int]:
    """Senses whose content is done but that lack a translation into a native language of this run
    (English: de/es/fr added to the reviewed TR→EN data). Definition and example stay as they are; only
    the missing translations are made (same translate → check → arbiter flow)."""
    wid = word["word_id"]
    senses = ctx.q("""SELECT s.* FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id
                      AND st.stage=? WHERE s.word_id=? AND st.status='done' ORDER BY s.sense_id""", (STAGE, wid))
    all_keys = [{"sense_key": x["sense_key"], "pos": x["pos"], "gloss": x["gloss"]}
                for x in ctx.q("SELECT * FROM senses WHERE word_id=? ORDER BY sense_id", (wid,))]
    stats = {"translations": 0, "review": 0}
    for s in senses:
        todo = missing_natives(ctx, s["sense_id"])
        if not todo:
            continue
        ex = ctx.q("SELECT text FROM examples WHERE sense_id=? AND lang=? ORDER BY example_id LIMIT 1",
                   (s["sense_id"], ctx.target.code))
        if not ex:
            continue
        base = {**prompt_vars.target_vars(ctx.target, fingerprint_langs(ctx)),
                "target_lang_name": lang_name(ctx.target.code), "lemma": word["lemma"], "pos": s["pos"],
                "sense_key": s["sense_key"], "gloss": s["gloss"], "cefr": s["cefr"], "example": ex[0]["text"],
                "other_senses": [k for k in all_keys if k["sense_key"] != s["sense_key"]]}
        tr = {n: translate_sense(ctx, s, base, n) for n in todo}
        with ctx.lock, ctx.conn:
            conn = ctx.conn
            sid = s["sense_id"]
            payload_base = {"lemma": word["lemma"], "pos": s["pos"], "sense_key": s["sense_key"],
                            "gloss": s["gloss"], "cefr": s["cefr"]}
            for native, t in tr.items():
                conn.execute("INSERT INTO translations(sense_id, lang, text, is_primary, decided_by) VALUES (?,?,?,?,?)",
                             (sid, native, t["primary"], 1, t["decided_by"]))
                for alt in t["alternatives"]:
                    conn.execute("INSERT OR IGNORE INTO translations(sense_id, lang, text, is_primary, decided_by) "
                                 "VALUES (?,?,?,?,?)", (sid, native, alt, 0, t["decided_by"]))
                record_comparison(conn, f"translation_{native}", "sense", sid, t["agreed"], {"a": t["a"], "b": t["b"]})
                record_comparison(conn, f"translation_accept_{native}", "sense", sid, t["accepted"],
                                  {"a": t["a"], "b": t["b"]})
                stats["translations"] += 1
                if t["review"]:   # the sense stays 'done' for its other pairs; the review fixes this pair
                    add_review(conn, "translation", "sense", sid, {**payload_base, **t["review"],
                               "current": t["primary"]}, reason="translation not settled by arbiter", lang=native)
                    stats["review"] += 1
    return stats
