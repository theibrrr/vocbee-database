"""JSON schemas for every prompt (keyed by prompt name). All object schemas
list every property as required and forbid extras (OpenAI strict mode)."""

from __future__ import annotations

import difflib

CEFR = {"type": "string", "enum": ["A1", "A2", "B1", "B2", "C1", "C2"]}
STR = {"type": "string"}
NESTR = {"type": "string", "minLength": 1}
BOOL = {"type": "boolean"}


def obj(**props) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def arr(items: dict, max_items: int | None = None) -> dict:
    s = {"type": "array", "items": items}
    if max_items is not None:
        s["maxItems"] = max_items
    return s


SCHEMAS: dict[str, dict] = {
    "senses_propose": obj(
        unsuitable=BOOL,
        unsuitable_reason=STR,
        senses=arr(obj(sense_key=NESTR, gloss=NESTR), 3),
    ),
    "senses_merge": obj(
        groups=arr(obj(sense_key=NESTR, gloss=NESTR, a_keys=arr(STR), b_keys=arr(STR))),
    ),
    "senses_vote": obj(
        votes=arr(obj(
            sense_key=NESTR, keep=BOOL, cefr=CEFR, game_eligible=BOOL,
            commonness_rank={"type": "integer"}, reason=STR,
        )),
    ),
    "senses_arbiter": obj(keep=BOOL, cefr=CEFR, game_eligible=BOOL, confident=BOOL, reason=STR),
    "translate": obj(translation=NESTR, alternatives=arr(STR, 3)),
    "translate_check": obj(acceptable=BOOL, reason=STR),
    "translate_arbiter": obj(primary=NESTR, alternatives=arr(STR, 3), confident=BOOL, reason=STR),
    "content_generate": obj(definition=NESTR, example=NESTR, form_used=NESTR),
    "content_audit": obj(
        passed=BOOL,
        checks=obj(
            definition_matches_sense=BOOL,
            definition_avoids_lemma=BOOL,
            example_matches_sense=BOOL,
            example_level_ok=BOOL,
            natural_and_grammatical=BOOL,
            no_sensitive_content=BOOL,
        ),
        feedback=STR,
    ),
    "content_arbiter": obj(
        accept=BOOL, definition=NESTR, example=NESTR, form_used=NESTR, confident=BOOL, reason=STR,
    ),
}


# Version-specific overrides: "<name>.<version>" -> schema
SCHEMAS["translate_check.v2"] = obj(acceptable=BOOL, better={"type": "string", "enum": ["own", "proposed", "equal"]},
                                    reason=STR)
# v2 design (2026-10-11): word-level senses, every sense carries its POS.
# maxItems is a hard ceiling; limits.max_senses_per_word is applied in code.
SCHEMAS["senses_propose.v3"] = obj(
    unsuitable=BOOL,
    unsuitable_reason=STR,
    senses=arr(obj(sense_key=NESTR, pos=NESTR, gloss=NESTR), 6),
)
# v4 (2026-10-11): translation fingerprint per sense (tr/de/es) — the code merges duplicates.
SCHEMAS["senses_propose.v4"] = obj(
    unsuitable=BOOL,
    unsuitable_reason=STR,
    senses=arr(obj(sense_key=NESTR, pos=NESTR, gloss=NESTR,
                   fingerprint=arr(obj(lang=NESTR, word=STR), 5)), 6),
)
SCHEMAS["senses_propose.v5"] = SCHEMAS["senses_propose.v4"]   # v5 = v4 + French in the fingerprint
SCHEMAS["senses_merge.v2"] = obj(
    groups=arr(obj(sense_key=NESTR, pos=NESTR, gloss=NESTR, a_keys=arr(STR), b_keys=arr(STR))),
)
# definition = hint (word family), example = cloze hint (context)
SCHEMAS["content_audit.v2"] = obj(
    passed=BOOL,
    checks=obj(
        definition_matches_sense=BOOL,
        definition_avoids_lemma=BOOL,
        example_matches_sense=BOOL,
        example_level_ok=BOOL,
        example_gives_context=BOOL,
        natural_and_grammatical=BOOL,
        no_sensitive_content=BOOL,
    ),
    feedback=STR,
)

# v2/v3 (pilot 5): same output shape; the prompts add the example sentence and the other senses.
SCHEMAS["translate_check.v3"] = SCHEMAS["translate_check.v2"]
SCHEMAS["translate_check.v4"] = SCHEMAS["translate_check.v2"]   # v4 (pilot 6): sense first, example second

# v3 (500-word scale test): example_gives_context -> example_not_definition (no restated definitions)
SCHEMAS["content_audit.v3"] = obj(
    passed=BOOL,
    checks=obj(
        definition_matches_sense=BOOL,
        definition_avoids_lemma=BOOL,
        example_matches_sense=BOOL,
        example_level_ok=BOOL,
        example_not_definition=BOOL,
        natural_and_grammatical=BOOL,
        no_sensitive_content=BOOL,
    ),
    feedback=STR,
)


# ---------------------------------------------------------------- decision 62: any target language
GENDER = {"type": "string", "enum": ["m", "f", "n", ""]}
SCHEMAS["senses_propose.v6"] = SCHEMAS["senses_propose.v5"]       # same shape; fingerprint languages are a parameter
SCHEMAS["senses_vote.v5"] = SCHEMAS["senses_vote"]
SCHEMAS["senses_vote.v6"] = SCHEMAS["senses_vote"]               # decision 64: derived-word rule
SCHEMAS["content_generate.v4"] = obj(definition=NESTR, example=NESTR, form_used=NESTR, gender=GENDER)
SCHEMAS["content_audit.v4"] = obj(
    passed=BOOL,
    checks=obj(
        definition_matches_sense=BOOL,
        definition_avoids_lemma=BOOL,
        example_matches_sense=BOOL,
        example_level_ok=BOOL,
        example_not_definition=BOOL,
        natural_and_grammatical=BOOL,
        no_sensitive_content=BOOL,
        gender_ok=BOOL,
    ),
    feedback=STR,
)
SCHEMAS["content_arbiter.v4"] = obj(accept=BOOL, definition=NESTR, example=NESTR, form_used=NESTR, gender=GENDER,
                                    confident=BOOL, reason=STR)
SCHEMAS["translate.v4"] = SCHEMAS["translate"]
SCHEMAS["translate_check.v5"] = SCHEMAS["translate_check.v2"]
SCHEMAS["translate_arbiter.v4"] = SCHEMAS["translate_arbiter"]


def schema_for(name: str, version: str) -> dict:
    return SCHEMAS.get(f"{name}.{version}", SCHEMAS[name])


# ---------------------------------------------------------------- repairs
# Small, safe fixes applied to a parsed answer BEFORE schema validation, for known
# model slips that would otherwise fail every retry. The schema (and the prompt
# text, hence the cache key) stays the same.

def _repair_translate_check(out, v: dict):
    """Scale test (2026-10-11): DeepSeek twice put a translation into 'better'
    ('müfettiş', 'sahip') instead of own/proposed/equal; six retries failed."""
    if isinstance(out, dict) and out.get("better") not in (None, "own", "proposed", "equal"):
        b = str(out["better"]).strip().lower()
        own = str(v.get("own", "")).strip().lower()
        prop = str(v.get("proposed", "")).strip().lower()
        out = {**out, "better": "own" if b == own else "proposed" if b == prop else "equal"}
    return out


_VOTE_KEYS = ("sense_key", "keep", "cefr", "game_eligible", "commonness_rank", "reason")


def _fix_misspelled_keys(x: dict, keys: tuple[str, ...]) -> dict:
    """TR full run (2026-10-17): DeepSeek wrote 'cef' for 'cefr' ('rağmen') in all six retries, twice.
    An unknown key that is the only close match of a missing key (difflib ≥ 0.75) is renamed."""
    missing = [k for k in keys if k not in x]
    extra = [k for k in x if k not in keys]
    for k in missing:
        close = difflib.get_close_matches(k, extra, n=2, cutoff=0.75)
        if len(close) == 1:
            x = {(k if key == close[0] else key): val for key, val in x.items()}
            extra.remove(close[0])
    return x


def _repair_senses_vote(out, v: dict):
    """Full run (2026-10-12): DeepSeek added an extra 'pos' key to a vote ('broken');
    six retries failed. Extra keys are dropped; missing keys still fail validation
    (unless an extra key is a misspelling of the missing one)."""
    if isinstance(out, dict) and isinstance(out.get("votes"), list):
        votes = [_fix_misspelled_keys(x, _VOTE_KEYS) if isinstance(x, dict) else x for x in out["votes"]]
        out = {**out, "votes": [{k: x[k] for k in _VOTE_KEYS if k in x} if isinstance(x, dict) else x
                                for x in votes]}
    return out


REPAIRS = {"translate_check": _repair_translate_check, "senses_vote": _repair_senses_vote}


def repair(name: str, out, variables: dict):
    fn = REPAIRS.get(name)
    return fn(out, variables) if fn else out


# decision 68: worked examples only (same output shapes)
SCHEMAS["senses_propose.v7"] = SCHEMAS["senses_propose.v6"]
SCHEMAS["senses_vote.v7"] = SCHEMAS["senses_vote.v6"]
SCHEMAS["content_generate.v5"] = SCHEMAS["content_generate.v4"]
SCHEMAS["content_audit.v5"] = SCHEMAS["content_audit.v4"]
SCHEMAS["translate.v5"] = SCHEMAS.get("translate.v4", SCHEMAS["translate"])

# decision 73: report-only review of the finished content (tools/deepseek_review.py); nothing is applied
REVIEW_FIELDS = ["sense", "cefr", "gender", "definition", "example",
                 "translation_en", "translation_tr", "translation_de", "game"]
SCHEMAS["content_review"] = obj(
    issues=arr(obj(
        id={"type": "integer"},
        field={"type": "string", "enum": REVIEW_FIELDS},
        severity={"type": "string", "enum": ["error", "improvement"]},
        confidence={"type": "string", "enum": ["high", "medium"]},
        problem=NESTR,
        suggestion=STR,
    )),
)
