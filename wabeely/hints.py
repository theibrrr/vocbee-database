"""Hint texts for the star (★) button — built deterministically at export, no AI.

Ladder (decision 90, 2026-10-29; order is data in content.db `hint_types`, the app keeps its own ladder):
  1. definition         — target-language definition (word-family-free, see checks.py)
  2. cloze              — the target example sentence with the word blanked out
  3. native_definition  — the definition in the native language (written by AI, see wabeely/native.py)
  4. native_cloze       — the native example sentence with the native equivalent blanked out (decision 96)
  5. translation        — primary native-language equivalent (the app's ladder goes to "reveal word" after 4)

`gives_away` marks a hint that nearly spells the answer (raket → RACKET) so the
app can price or hide it. Prices / ads / coins are decided in the app, never here.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

from wabeely import checks, morph

BLANK = "____"

HINT_TYPES = [
    # hint_type, text_lang (target|native), default_order, strength (1 = gives little away … 3 = a lot)
    ("definition", "target", 1, 1),
    ("cloze", "target", 2, 2),
    ("native_definition", "native", 3, 2),
    ("native_cloze", "native", 4, 2),
    ("translation", "native", 5, 3),
]

_LETTERS = re.compile(r"[^\W\d_]+", re.UNICODE)
_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)


def word_spans(example: str, lang: str, lemma: str, form_used: str | None = None) -> list[tuple[int, int]]:
    """Character spans (start, end) of the word in the example sentence — the cloze blanks and the app
    highlights (decision 63). What is covered:
      * en: the word without an apostrophe ending (the cat's → "cat"), as before;
      * fr: the word after an elision (l'eau → "eau");
      * tr, de, es: the whole token, suffixes included (yüzümü, Ankara'ya → whole word; decision 58/D4)."""
    if " " in lemma.strip():
        sp = phrase_spans(example, lang, lemma)
        if sp or not (form_used or "").strip():
            return sp
        # review of 2026-10-18: the analyser misses some forms (aynı fikirde olmadık, uygun olur); the recorded
        # form_used, found as is in the sentence, is the span then
        m = re.search(re.escape(form_used.strip()), example, re.IGNORECASE)
        return [(m.start(), m.end())] if m else []
    fu = form_used.strip().lower() if form_used else None
    spans = []
    for m in _WORD.finditer(example):
        tok = m.group(0)
        low = tok.lower()
        head, sep, tail = low.partition("'")
        if lang == "fr" and sep:
            cand = [(tail, m.start() + len(head) + 1, m.end()), (low, m.start(), m.end())]
        elif lang == "en" and sep:  # the cat's → ____'s (as before decision 63)
            cand = [(head, m.start(), m.start() + len(head)), (low, m.start(), m.end())]
        elif sep:  # tr Ankara'ya: the suffix belongs to the word
            cand = [(low, m.start(), m.end()), (head, m.start(), m.end())]
        else:
            cand = [(low, m.start(), m.end())]
        for word, a, b in cand:
            if word and (word == fu or morph.is_form(lang, word, lemma)):
                spans.append((a, b))
                break
    if not spans and fu:
        # decision 71: de E-Mail, T-Shirt (the token pattern splits at the hyphen) and a split separable verb
        # (stellte sich heraus): the recorded form_used, found as is in the sentence, is the span
        m = re.search(r"(?<!\w)" + re.escape(form_used.strip()) + r"(?!\w)", example, re.IGNORECASE)
        if m:
            spans.append((m.start(), m.end()))
    return spans


def phrase_spans(example: str, lang: str, lemma: str) -> list[tuple[int, int]]:
    """Multiword lemma (tr yardım etmek, de Rad fahren): one span per word of the lemma; words that come
    in between (Ich fahre jeden Morgen Rad) stay visible."""
    found = list(_LETTERS.finditer(example))
    words = [m.group(0).lower() for m in found]
    spans = [(found[k].start(), found[k].end()) for h in checks.phrase_hits_any_order(words, lang, lemma)
             for k in sorted(h)]
    merged: list[tuple[int, int]] = []
    for a, b in spans:   # adjacent words of the lemma become one blank (yardım ettim → ____, d'accord → ____)
        if merged and not example[merged[-1][1]:a].strip(" '’"):
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def highlight_span(example: str, lang: str, lemma: str, form_used: str | None = None) -> tuple[int, int] | None:
    """First occurrence (the example contains the word exactly once — checks.check_example)."""
    sp = word_spans(example, lang, lemma, form_used)
    if not sp:
        return None
    if " " in lemma.strip():   # multiword: from its first to its last word
        return min(a for a, _ in sp), max(b for _, b in sp)
    return sp[0]


def cloze(example: str, lang: str, lemma: str, form_used: str | None = None) -> str | None:
    """Replace every occurrence of the word (any inflected form, or the recorded
    form_used) with a blank. None if the word cannot be found."""
    sp = word_spans(example, lang, lemma, form_used)
    if not sp:
        return None
    out, last = [], 0
    for a, b in sp:
        out.append(example[last:a])
        out.append(BLANK)
        last = b
    out.append(example[last:])
    return "".join(out)


def _fold(text: str) -> str:
    t = text.lower().replace("ı", "i")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"[^a-z]", "", t)


def similarity(a: str, b: str) -> float:
    fa, fb = _fold(a), _fold(b)
    if not fa or not fb:
        return 0.0
    return SequenceMatcher(None, fa, fb).ratio()


def translation_gives_away(translation: str, answer: str, threshold: float = 0.70) -> bool:
    """raket / RACKET, banka / BANK, türbülans / TURBULENCE, otel / HOTEL -> True; çay / TEA -> False.
    Threshold 0.70 (pilot 3: türbülans 0.74, inisiyatif 0.70 were missed at 0.75; the next
    value below was plaka / PLATE at 0.60)."""
    fa, fb = _fold(translation), _fold(answer)
    if not fa or not fb:
        return False
    if len(min(fa, fb, key=len)) >= 4 and (fa in fb or fb in fa):
        return True
    return similarity(translation, answer) >= threshold


def definition_gives_away(definition: str, lang: str, lemma: str) -> bool:
    return bool(checks.family_words(definition, lang, lemma))


def cloze_gives_away(cloze_text: str, lang: str, lemma: str) -> bool:
    """A word left in the blanked sentence still reveals the answer ('email' for MAIL)."""
    return bool(checks.leaking_words(cloze_text.replace(BLANK, " "), lang, lemma))
