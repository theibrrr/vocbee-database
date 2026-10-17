"""Deterministic content checks (free and exact) — always run before any model
sees the content. Each function returns a list of problems (empty = pass),
phrased so they can be fed back to the generator as-is."""

from __future__ import annotations

import re
import unicodedata

from vocbee import morph
from vocbee.lang import LanguageProfile

_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)


def tokens(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text)]


def word_count(text: str) -> int:
    return len(tokens(text))


def contains_lemma(text: str, lang: str, lemma: str) -> bool:
    fs = morph.forms(lang, lemma, None)
    toks = tokens(text)
    return any(t in fs or t.split("'")[0] in fs for t in toks)


# Common definition words that are never treated as "same family" (unless an exact form).
_FAMILY_SAFE = {"something", "someone", "somebody", "somewhere", "anything", "anyone", "everything", "everyone",
                "nothing", "person", "people", "thing", "things", "place", "other", "another"}


def same_family(token: str, lemma: str, min_prefix: int = 4) -> bool:
    """Rough word-family test for hint safety: 'call' ~ 'caller', 'teach' ~ 'teacher'.
    True if both words are >= min_prefix long, share a prefix of >= min_prefix letters
    and differ by at most one letter beyond that prefix in the shorter word.
    (Inflected forms are caught separately via morph.forms.)"""
    t, l = token.lower(), lemma.lower()
    if t == l:
        return True
    if t in _FAMILY_SAFE or min(len(t), len(l)) < min_prefix:
        return False
    p = 0
    for a, b in zip(t, l):
        if a != b:
            break
        p += 1
    return p >= min_prefix and p >= min(len(t), len(l)) - 1


def family_words(text: str, lang: str, lemma: str) -> list[str]:
    """Tokens of `text` that are a form of `lemma` or look like the same word family."""
    fs = morph.forms(lang, lemma, None)
    out = []
    for t in tokens(text):
        base = t.split("'")[0]
        if t in fs or base in fs or same_family(base, lemma):
            out.append(t)
    return out


def check_definition(text: str, *, lang: str, lemma: str, max_words: int = 15) -> list[str]:
    problems = []
    if not text.strip():
        return ["definition is empty"]
    n = word_count(text)
    if n > max_words:
        problems.append(f"definition has {n} words; it must be at most {max_words} words")
    if contains_lemma(text, lang, lemma):
        problems.append(f"definition must not contain the word '{lemma}' or any form of it")
    else:
        fam = family_words(text, lang, lemma)
        if fam:
            problems.append(f"definition must not use words from the same word family as '{lemma}' "
                            f"(found: {', '.join(sorted(set(fam)))}); it is shown as a hint before the word is found")
    return problems


def check_definition_form(text: str, *, pos: str, profile) -> list[str]:
    """Language-specific shape of a definition (en: a verb definition starts with 'to ')."""
    prefix = getattr(profile, "verb_definition_prefix", "")
    if pos == "verb" and prefix and not text.strip().lower().startswith(prefix.lower()):
        return [f"a verb definition must start with '{prefix.strip()}' "
                f"(e.g. '{prefix}direct the work of a group', not 'direct the work of a group')"]
    return []


def leaking_words(text: str, lang: str, lemma: str) -> list[str]:
    """Words other than the target word itself that would give it away once the
    target is blanked out: the same family ('teaches' for 'teacher') or a word that
    ends with it ('email' for 'mail')."""
    fs = morph.forms(lang, lemma, None)
    l = lemma.lower()
    out = []
    for t in tokens(text):
        base = t.split("'")[0]
        if base in fs or t in fs:
            continue
        if same_family(base, l) or (len(l) >= 4 and base.endswith(l) and len(base) <= len(l) + 2):
            out.append(t)
    return out


def check_example(text: str, *, lang: str, lemma: str, min_words: int = 5, max_words: int = 12) -> list[str]:
    problems = []
    if not text.strip():
        return ["example is empty"]
    n = word_count(text)
    if not (min_words <= n <= max_words):
        problems.append(f"example has {n} words; it must have {min_words}-{max_words} words")
    if not contains_lemma(text, lang, lemma):
        problems.append(f"example must contain the word '{lemma}' (an inflected form is fine)")
    else:
        fs = morph.forms(lang, lemma, None)
        n_used = sum(t in fs or t.split("'")[0] in fs for t in tokens(text))
        if n_used > 1:   # scale test: "Workers bottle juice in sealed bottles", "We danced at the school dance"
            problems.append(f"example must contain the word '{lemma}' only once (found {n_used} times); "
                            f"the sentence is shown with every form of it blanked out")
        leak = leaking_words(text, lang, lemma)
        if leak:
            problems.append(f"example must not contain other words built from '{lemma}' (found: "
                            f"{', '.join(sorted(set(leak)))}); the sentence is shown with '{lemma}' blanked out")
    return problems


def check_translation(text: str, *, max_words: int = 6, lang: LanguageProfile | None = None) -> list[str]:
    if not text or not text.strip():
        return ["translation is empty"]
    if lang is not None and not lang.text_chars_ok(text.strip()):
        return [f"translation contains characters outside the {lang.name_en} alphabet"]
    if word_count(text) > max_words:
        return [f"translation is longer than {max_words} words; give a short dictionary-style equivalent"]
    return []


def token_jaccard(a: str, b: str) -> float:
    ta, tb = set(tokens(a)), set(tokens(b))
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def check_not_duplicate(text: str, others: list[str], what: str, max_similarity: float = 0.6) -> list[str]:
    """Same text, or nearly the same words as another sense's text (pilot 4: 'I am sorry for
    breaking your cup.' vs '... cup yesterday.' = 0.88; real sibling pairs stayed <= 0.40)."""
    key = normalize_basic(text)
    for o in others:
        if o and (normalize_basic(o) == key or token_jaccard(text, o) >= max_similarity):
            return [f"{what} is (almost) the same as the {what} of another sense of this word: '{o}'; "
                    f"write a clearly different one"]
    return []


def check_spelling(text: str, *, lang, lemma: str) -> list[str]:
    """Preferred spelling of the language (en: American). Forms of the lemma itself are skipped."""
    if lang is None or not (lang.spelling_words or lang.spelling_stems or lang.spelling_ise_stems):
        return []
    fs = morph.forms(lang.code, lemma, None)
    fixes = []
    for t in tokens(text):
        base = t.split("'")[0]
        if base in fs:
            continue
        us = lang.preferred_spelling(base)
        if us and us != base:
            fixes.append(f"{us} (not {base})")
    if fixes:
        return [f"use American spelling: {', '.join(dict.fromkeys(fixes))}"]
    return []


def tidy_definition(text: str, known_words: set[str] | None = None) -> str:
    """Dictionary style: no final period; first letter lower case when the first word is an
    ordinary word ('Much better than others.' -> 'much better than others')."""
    t = " ".join(text.split()).strip()
    while t.endswith(".") and not t.endswith(".."):
        t = t[:-1].rstrip()
    if t and t[0].isupper():
        first = tokens(t[:40])[:1]
        if first and first[0] != "i" and (known_words is None or first[0] in known_words):
            t = t[0].lower() + t[1:]
    return t


def normalize_basic(text: str) -> str:
    return " ".join(tokens(text))


def _edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def spelling_variant(a: str, b: str, lang: LanguageProfile) -> bool:
    """True if two equivalents are the same word spelled differently (pilot 6: 'siluet' /
    'silüet', 'mahkum' / 'mahkûm'): equal once the circumflex is
    dropped, or one edit apart when both are 5+ letters and start the same way."""
    def fold(t: str) -> str:
        t = unicodedata.normalize("NFD", normalize_for_compare(t, lang)).replace("\u0302", "")
        return unicodedata.normalize("NFC", t)
    x, y = fold(a), fold(b)
    if x == y:
        return True
    return min(len(x), len(y)) >= 5 and x[:3] == y[:3] and _edit_distance(x, y) <= 1


def normalize_for_compare(text: str, lang: LanguageProfile) -> str:
    """Language-aware comparison key: language case rules (tr: I->ı, İ->i),
    NFC, punctuation stripped, whitespace collapsed."""
    t = unicodedata.normalize("NFC", text.strip())
    t = lang.lower(t)
    t = re.sub(r"[^\w\s]", " ", t, flags=re.UNICODE)
    return " ".join(t.split())
