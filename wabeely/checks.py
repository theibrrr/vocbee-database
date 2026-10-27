"""Deterministic content checks (free and exact) — always run before any model
sees the content. Each function returns a list of problems (empty = pass),
phrased so they can be fed back to the generator as-is."""

from __future__ import annotations

import re
import unicodedata

from wabeely import morph
from wabeely.lang import LanguageProfile

_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)


def tokens(text: str) -> list[str]:
    # "İ".lower() is "i" + a combining dot, so "İsabet" would never match "isabet" (review of 2026-10-18)
    return [t.replace("İ", "i").lower() for t in _TOKEN.findall(text)]


def word_count(text: str) -> int:
    return len(tokens(text))


def bases(token: str, lang: str) -> list[str]:
    """Candidate words inside a token with an apostrophe: en don't → don, tr Ankara'ya → ankara,
    fr l'eau / d'accord → eau / accord (elision: the word follows the apostrophe)."""
    if "'" not in token:
        return [token]
    head, _, tail = token.partition("'")
    if lang == "fr":
        return [token, tail, head]
    return [token, head]


def main_base(token: str, lang: str) -> str:
    """The word part of a token: fr l'eau → eau, en don't → don, tr Ankara'ya → ankara."""
    if "'" not in token:
        return token
    head, _, tail = token.partition("'")
    return tail if lang == "fr" else head


def is_form_token(token: str, lang: str, lemma: str) -> bool:
    return any(morph.is_form(lang, b, lemma) for b in bases(token, lang) if b)


# Light verbs of multiword lemmas (yardım etmek, faire attention): not "the same word family" on their own.
LIGHT_WORDS = {
    "tr": {"etmek", "olmak", "yapmak", "vermek", "almak", "çekmek", "kılmak", "eylemek", "tutmak", "düşmek", "bir"},
    "fr": {"être", "avoir", "faire", "se", "de", "d", "du", "la", "le", "les", "un", "une", "à", "en"},
    "es": {"ser", "estar", "tener", "hacer", "dar", "de", "del", "la", "el", "los", "las", "un", "una", "a", "en"},
    "de": {"sein", "haben", "machen", "werden", "sich", "der", "die", "das", "ein", "eine", "zu", "in", "an"},
    "en": {"be", "have", "make", "do", "get", "take", "a", "an", "the", "to", "of"},
}


def phrase_hits(words: list[str], lang: str, lemma: str, max_gap: int = 2) -> list[list[int]]:
    """Index ranges (first, last+1) of a multiword lemma in a word list. Every part may be inflected
    (yardım ettim, a fait attention) and up to `max_gap` words may come between two parts
    (nous sommes enfin d'accord, ich habe es ihm leicht gemacht)."""
    parts = tokens(lemma.replace("'", " ").replace("’", " "))
    if not parts:
        return []

    def match(w: str, part: str) -> bool:
        return w == part or morph.is_form(lang, w, part)

    out, i = [], 0
    while i < len(words):
        if not match(words[i], parts[0]):
            i += 1
            continue
        idx, ok = [i], True
        for part in parts[1:]:
            pos = idx[-1]
            nxt = next((k for k in range(pos + 1, min(pos + 2 + max_gap, len(words))) if match(words[k], part)), None)
            if nxt is None:
                ok = False
                break
            idx.append(nxt)
        if ok:
            out.append(idx)        # word indexes of the parts (words in between are not part of the lemma)
            i = idx[-1] + 1
        else:
            i += 1
    return out


def phrase_ranges(words: list[str], lang: str, lemma: str, max_gap: int = 2) -> list[tuple[int, int]]:
    return [(h[0], h[-1] + 1) for h in phrase_hits(words, lang, lemma, max_gap)]


def phrase_hits_any_order(words: list[str], lang: str, lemma: str) -> list[list[int]]:
    """German verb-second order: "Rad fahren" → "Ich fahre jeden Morgen Rad" (verb first, noun later)."""
    found = phrase_hits(words, lang, lemma)
    parts = tokens(lemma)
    if found or lang != "de" or len(parts) != 2:
        return found
    return phrase_hits(words, lang, f"{parts[1]} {parts[0]}", max_gap=4)


def phrase_ranges_any_order(words: list[str], lang: str, lemma: str) -> list[tuple[int, int]]:
    return [(min(h), max(h) + 1) for h in phrase_hits_any_order(words, lang, lemma)]


def phrase_matches(text: str, lang: str, lemma: str) -> list[tuple[int, int]]:
    return phrase_ranges_any_order(tokens(text.replace("'", " ").replace("’", " ")), lang, lemma)


def contains_lemma(text: str, lang: str, lemma: str) -> bool:
    if " " in lemma.strip():
        return bool(phrase_matches(text, lang, lemma))
    return any(is_form_token(t, lang, lemma) for t in tokens(text))


def count_lemma(text: str, lang: str, lemma: str) -> int:
    if " " in lemma.strip():
        return len(phrase_matches(text, lang, lemma))
    return sum(is_form_token(t, lang, lemma) for t in tokens(text))


def content_parts(lemma: str, lang: str) -> list[str]:
    """The words of a multiword lemma that would give it away (not the light verb / articles)."""
    light = LIGHT_WORDS.get(lang, set())
    return [p for p in tokens(lemma.replace("'", " ")) if p not in light and len(p) >= 3]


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


def compound_part(token: str, lemma: str, lang: str) -> bool:
    """German compounds share words: Klassenzimmer ~ Klasse / Zimmer, Bankkonto ~ Bank."""
    if lang != "de":
        return False
    t, l = token.lower(), lemma.lower()
    if t == l or min(len(t), len(l)) < 4:
        return False
    return l in t or (len(t) >= 5 and (l.startswith(t) or l.endswith(t)))


def family_words(text: str, lang: str, lemma: str) -> list[str]:
    """Tokens of `text` that are a form of `lemma` or look like the same word family.
    Multiword lemma: any form / family member of its content words (yardım etmek: "yardımcı")."""
    if " " in lemma.strip():
        return sorted({w for part in content_parts(lemma, lang) for w in family_words(text, lang, part)})
    l = lemma.lower()
    out = []
    for t in tokens(text):
        b = main_base(t, lang)
        if is_form_token(t, lang, lemma) or same_family(b, l) or compound_part(b, l, lang):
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
    """Language-specific shape of a verb definition (languages/<lang>.yaml → definition):
    en starts with 'to '; tr ends with an infinitive (-mak/-mek); de ends with an infinitive (-en/-n);
    es / fr start with an infinitive."""
    if pos != "verb":
        return []
    prefix = getattr(profile, "verb_definition_prefix", "")
    if prefix and not text.strip().lower().startswith(prefix.lower()):
        return [f"a verb definition must start with '{prefix.strip()}' "
                f"(e.g. '{prefix}direct the work of a group', not 'direct the work of a group')"]
    toks = tokens(text)
    if not toks:
        return []
    last = getattr(profile, "verb_def_last_endings", ())
    if last and not toks[-1].endswith(tuple(last)):
        return [f"a verb definition must be a phrase that ends with an infinitive "
                f"(last word ending in {' / '.join('-' + e for e in last)})"]
    first = getattr(profile, "verb_def_first_endings", ())
    if first:
        head = toks[0].split("'")[-1] if "'" in toks[0] else toks[0]
        if head in ("se", "s") and len(toks) > 1:
            head = toks[1]
        if not head.endswith(tuple(first)):
            return [f"a verb definition must start with an infinitive "
                    f"(first word ending in {' / '.join('-' + e for e in first)})"]
    return []


def leaking_words(text: str, lang: str, lemma: str) -> list[str]:
    """Words other than the target word itself that would give it away once the
    target is blanked out: the same family ('teaches' for 'teacher') or a word that
    ends with it ('email' for 'mail')."""
    if " " in lemma.strip():
        # tokens of the phrase itself are fine; other members of its content words' families leak
        inside = set()
        toks = tokens(text.replace("'", " ").replace("’", " "))
        for a, b in phrase_matches(text, lang, lemma):
            inside |= set(toks[a:b])
        return sorted({w for part in content_parts(lemma, lang) for w in leaking_words(text, lang, part)
                       if w not in inside} | {t for part in content_parts(lemma, lang) for t in toks
                                              if t not in inside and morph.is_form(lang, t, part)})
    l = lemma.lower()
    out = []
    for t in tokens(text):
        if is_form_token(t, lang, lemma):
            continue
        base = main_base(t, lang)
        if (same_family(base, l) or (len(l) >= 4 and base.endswith(l) and len(base) <= len(l) + 2)
                or compound_part(base, l, lang)):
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
        n_used = count_lemma(text, lang, lemma)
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
    fixes = []
    for t in tokens(text):
        base = t.split("'")[0]
        if morph.is_form(lang.code, base, lemma):
            continue
        us = lang.preferred_spelling(base)
        if us and us != base:
            fixes.append(f"{us} (not {base})")
    if fixes:
        return [f"use American spelling: {', '.join(dict.fromkeys(fixes))}"]
    return []


def tidy_definition(text: str, known_words: set[str] | None = None, nouns: set[str] | None = None) -> str:
    """Dictionary style: no final period; first letter lower case when the first word is an
    ordinary word ('Much better than others.' -> 'much better than others').
    nouns (German): forms of capitalized nouns keep their capital even when the same spelling is also a form of an
    ordinary word ('Waren' goods / 'waren' were, 'Fehler' / 'fehl'; 71 DE definitions, decision 74)."""
    t = " ".join(text.split()).strip()
    while t.endswith(".") and not t.endswith(".."):
        t = t[:-1].rstrip()
    if t and t[0].isupper():
        first = tokens(t[:40])[:1]
        if first and nouns and first[0] in nouns:
            return t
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
