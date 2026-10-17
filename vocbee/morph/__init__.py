"""Morphology plug-ins per language (only what deterministic checks need)."""

from __future__ import annotations

from typing import Callable

from vocbee.morph import en

_FORMS: dict[str, Callable[[str, str | None], set[str]]] = {"en": en.forms}


def forms(lang: str, lemma: str, pos: str | None = None) -> set[str]:
    fn = _FORMS.get(lang)
    if fn is None:
        return {lemma.lower()}
    return fn(lemma, pos)
