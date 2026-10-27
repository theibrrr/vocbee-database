"""Morphology plug-ins per language (only what deterministic checks need).

* forms(lang, lemma, pos) — a finite set of inflected forms (en rules; de/es/fr Wikidata CC0 + rules);
* is_form(lang, token, lemma, pos) — the question the checks really ask. Turkish answers it with the
  Zemberek analyser (forms cannot be listed for an agglutinative language); other languages look the token
  up in forms()."""

from __future__ import annotations

from functools import lru_cache
from typing import Callable

from wabeely.morph import de, en, es, fr, tr

_FORMS: dict[str, Callable[[str, str | None], set[str]]] = {
    "en": en.forms, "de": de.forms, "es": es.forms, "fr": fr.forms, "tr": tr.forms}
_IS_FORM: dict[str, Callable[[str, str, str | None], bool]] = {"tr": tr.is_form}


@lru_cache(maxsize=50_000)
def _forms_cached(lang: str, lemma: str, pos: str | None) -> frozenset[str]:
    fn = _FORMS.get(lang)
    return frozenset(fn(lemma, pos)) if fn else frozenset({lemma.lower()})


def forms(lang: str, lemma: str, pos: str | None = None) -> set[str]:
    return set(_forms_cached(lang, lemma, pos))


def is_form(lang: str, token: str, lemma: str, pos: str | None = None) -> bool:
    fn = _IS_FORM.get(lang)
    if fn is not None:
        return fn(token, lemma, pos)
    return token.lower() in _forms_cached(lang, lemma, pos)
