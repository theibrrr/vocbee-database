"""Inflected forms from Wikidata Lexemes (CC0, decision 63): data/derived/wikidata/<lang>_forms.tsv
(written by tools/reduce_wikidata_lexemes.py). Build-time checks only; lazily loaded once per language.
If the table is missing the rule-based forms of each language module are used alone."""

from __future__ import annotations

import csv
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=None)
def table(lang: str) -> dict[str, frozenset[str]]:
    """lemma (lower case) -> its forms (lower case). Empty dict when the file is not there."""
    path = ROOT / "data" / "derived" / "wikidata" / f"{lang}_forms.tsv"
    if not path.exists():
        return {}
    out: dict[str, set[str]] = defaultdict(set)
    with open(path, encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        for r in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE):
            form, lemma = r["form"].strip().lower(), r["lemma"].strip().lower()
            if form and lemma and " " not in form:
                out[lemma].add(form)
    return {k: frozenset(v) for k, v in out.items()}


def forms(lang: str, lemma: str) -> set[str]:
    return set(table(lang).get(lemma.lower(), ()))


@lru_cache(maxsize=None)
def nouns(lang: str) -> frozenset[str]:
    """Noun lemmas of <lang>_lexemes.tsv and their forms (lower case); empty when the file is not there.
    Decision 74: a German definition may start with a noun outside our word list ("Essen und Trinken …")."""
    path = ROOT / "data" / "derived" / "wikidata" / f"{lang}_lexemes.tsv"
    if not path.exists():
        return frozenset()
    out: set[str] = set()
    with open(path, encoding="utf-8") as f:
        rows = (line for line in f if not line.startswith("#"))
        for r in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["pos"] == "noun" and r["lemma"].strip():
                lemma = r["lemma"].strip().lower()
                out.add(lemma)
                out |= table(lang).get(lemma, frozenset())
    return frozenset(out)
