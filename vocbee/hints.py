"""Hint texts for the star (★) button — built deterministically at export, no AI.

Ladder (user decision 2026-10-11, order is data in content.db `hint_types`):
  1. definition   — target-language definition (word-family-free, see checks.py)
  2. translation  — primary native-language equivalent
  3. cloze        — the example sentence with the word blanked out

`gives_away` marks a hint that nearly spells the answer (raket → RACKET) so the
app can price or hide it. Prices / ads / coins are decided in the app, never here.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

from vocbee import checks, morph

BLANK = "____"

HINT_TYPES = [
    # hint_type, text_lang (target|native), default_order, strength (1 = gives little away … 3 = a lot)
    ("definition", "target", 1, 1),
    ("translation", "native", 2, 3),
    ("cloze", "target", 3, 2),
]

_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?", re.UNICODE)


def cloze(example: str, lang: str, lemma: str, form_used: str | None = None) -> str | None:
    """Replace every occurrence of the word (any inflected form, or the recorded
    form_used) with a blank. None if the word cannot be found."""
    targets = {f.lower() for f in morph.forms(lang, lemma, None)}
    if form_used:
        targets.add(form_used.strip().lower())
    hit = False

    def repl(m: re.Match) -> str:
        nonlocal hit
        tok = m.group(0)
        low = tok.lower()
        if low in targets or low.split("'")[0] in targets:
            hit = True
            rest = tok[len(low.split("'")[0]):] if "'" in tok and low.split("'")[0] in targets else ""
            return BLANK + rest
        return tok

    out = _WORD.sub(repl, example)
    return out if hit else None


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
