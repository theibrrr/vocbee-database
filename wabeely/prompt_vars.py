"""Language-specific prompt variables (decision 62) from languages/<code>.yaml → `prompt` (target) and
`translation` (native). Used by senses_propose.v6, senses_vote.v5, content_*.v4 and translate*.v4/v5.

The stages always pass these variables; older prompt versions simply do not contain the placeholders, so their
rendered text — and therefore the LLM cache key — does not change (English keeps its cache)."""

from __future__ import annotations

import json

from wabeely.lang import COMMON_POS, LanguageProfile

LEVELS = ["A1", "A2", "B1", "B2", "C1"]
CHOOSABLE_POS = sorted(COMMON_POS - {"unknown", "modal"})


def _names(codes: list[str]) -> list[str]:
    from wabeely.lang import load_language  # noqa: PLC0415 — avoid a cycle at import time
    return [f"{load_language(c).name_en} ({c})" for c in codes]


def join_and(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def fingerprint_langs_text(codes: list[str]) -> str:
    return join_and(_names(codes))


def pos_rule(pos_list: list[dict]) -> str:
    """'unknown' in the word's list: the model chooses the part of speech itself."""
    if pos_list and all(p["pos"] == "unknown" for p in pos_list):
        return ("one part of speech for this sense, chosen by you (the source list gives none): "
                + ", ".join(CHOOSABLE_POS) + ".")
    return "one part of speech copied from the word's list."


def allowed_pos(pos_order: list[str]) -> list[str]:
    """POS a proposed sense may have: the word's own list, or any shared POS when the list is 'unknown'."""
    if pos_order and all(p == "unknown" for p in pos_order):
        return list(CHOOSABLE_POS)
    return list(pos_order)


def _bullets(lines: list[str]) -> str:
    return "\n".join(f"- {x}" for x in lines)


# ---------------------------------------------------------------- decision 68: worked examples
AUDIT_CHECKS = ["definition_matches_sense", "definition_avoids_lemma", "example_matches_sense", "example_level_ok",
                "example_not_definition", "natural_and_grammatical", "no_sensitive_content", "gender_ok"]


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def worked_propose(items: list[dict], fp_langs: list[str]) -> str:
    out = []
    for i, it in enumerate(items, 1):
        senses = [{"sense_key": s["sense_key"], "pos": s["pos"], "gloss": s["gloss"],
                   "fingerprint": [{"lang": l, "word": s["fingerprint"][l]} for l in fp_langs if l in s["fingerprint"]]}
                  for s in it.get("senses", [])]
        res = {"unsuitable": bool(it.get("unsuitable_reason")), "unsuitable_reason": it.get("unsuitable_reason", ""),
               "senses": senses}
        out.append(f'{i}. Word "{it["word"]}" (parts of speech: {it["pos_list"]}) — {it["why"]}.\n   Output: {_j(res)}')
    return "\n".join(out)


def worked_vote(items: list[dict]) -> str:
    out = []
    for i, it in enumerate(items, 1):
        out.append(f'{i}. Word "{it["word"]}" (parts of speech: {it["pos_list"]}); candidates: '
                   f'{"; ".join(it["candidates"])}.\n   Output: {_j({"votes": it["votes"]})}')
    return "\n".join(out)


def worked_content(items: list[dict]) -> str:
    out = []
    for i, it in enumerate(items, 1):
        others = ", ".join(it.get("other_senses") or []) or "none"
        res = {"definition": it["definition"], "example": it["example"], "form_used": it["form_used"],
               "gender": it.get("gender", "")}
        out.append(f'{i}. Word "{it["word"]}" ({it["pos"]}), sense {it["sense_key"]}, {it["cefr"]}; other senses: '
                   f'{others} — {it["why"]}.\n   Output: {_j(res)}')
    return "\n".join(out)


def worked_audit(items: list[dict]) -> str:
    out = []
    for i, it in enumerate(items, 1):
        failed = set(it.get("failed") or [])
        res = {"passed": not failed, "checks": {k: k not in failed for k in AUDIT_CHECKS}, "feedback": it["feedback"]}
        out.append(f'{i}. Word "{it["word"]}" ({it["pos"]}), sense {it["sense_key"]}, {it["cefr"]}. '
                   f'Definition: {it["definition"]} | Example: {it["example"]} | Gender: {it.get("gender") or "-"}'
                   f'\n   Output: {_j(res)}')
    return "\n".join(out)


def worked_translate(items: list[dict], native: str) -> str:
    out = []
    for i, it in enumerate(it for it in items if native in (it.get("answers") or {})):
        others = ", ".join(it.get("other_senses") or []) or "none"
        out.append(f'{i + 1}. Word "{it["word"]}" ({it["pos"]}), sense {it["sense_key"]} — {it["gloss"]}; {it["cefr"]}; '
                   f'example: {it["example"]}; other senses: {others} — {it["why"]}.\n'
                   f'   Output: {_j(it["answers"][native])}')
    return "\n".join(out)


def target_vars(target: LanguageProfile, fp_langs: list[str]) -> dict:
    """Variables that depend on the TARGET language (the word being taught)."""
    p = target.prompt
    if not p:
        return {}
    ex = p["senses_example"]
    senses = [{"sense_key": s["sense_key"], "pos": s["pos"], "gloss": s["gloss"],
               "fingerprint": [{"lang": l, "word": s["fingerprint"][l]} for l in fp_langs if l in s["fingerprint"]]}
              for s in ex["senses"]]
    ce = p["content_example"]
    we = p.get("worked_examples") or {}
    return {
        "worked_examples_propose": worked_propose(we.get("senses_propose") or [], fp_langs),
        "worked_examples_vote": worked_vote(we.get("senses_vote") or []),
        "worked_examples_content": worked_content(we.get("content_generate") or []),
        "worked_examples_audit": worked_audit(we.get("content_audit") or []),
        "lemma_note": p.get("lemma_note", ""),
        "fingerprint_langs_text": fingerprint_langs_text(fp_langs),
        "example_word": ex["word"],
        "example_pos_list": ex["pos_list"],
        "example_output": json.dumps({"unsuitable": False, "unsuitable_reason": "", "senses": senses},
                                     ensure_ascii=False),
        "vote_example": json.dumps({"votes": p["vote_example"]}, ensure_ascii=False),
        "derived_word_example": p.get("derived_word_example", ""),
        "cefr_guide": _bullets([f"{lv}: {p['cefr_guide'][lv]}." for lv in LEVELS]),
        "definition_rules": _bullets(p["definition_rules"]),
        "word_family_examples": p["word_family_examples"],
        "example_pairs": "\n".join(f'  Bad: "{bad}" Good: "{good}"' for bad, good in p["example_pairs"]),
        "example_length": p["example_length"],
        "gender_rule": p["gender_rule"],
        "content_example_label": f"{ce['word']}, {ce['sense_key']}, {ce['cefr']}",
        "content_example": json.dumps({"definition": ce["definition"], "example": ce["example"],
                                       "form_used": ce["form_used"], "gender": ce.get("gender", "")},
                                      ensure_ascii=False),
    }


def native_vars(target: LanguageProfile, native: LanguageProfile) -> dict:
    """Variables that depend on the NATIVE language (the translation) — and the target's example word."""
    t = native.translation
    out = {"native_form_note": t.get("form_note", ""), "native_examples": t.get("examples", "")} if t else {}
    p = target.prompt
    if p:
        first = p["senses_example"]["senses"][0]
        word = first["fingerprint"].get(native.code) or ""
        out.update({
            "example_word": p["senses_example"]["word"],
            "example_sense_key": first["sense_key"],
            "translate_example": json.dumps({"translation": word, "alternatives": []}, ensure_ascii=False),
            "example_translation_json": json.dumps(word, ensure_ascii=False),
            "worked_examples_translate": worked_translate((p.get("worked_examples") or {}).get("translate") or [],
                                                          native.code),
        })
    return out
