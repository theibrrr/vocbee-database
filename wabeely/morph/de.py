"""German inflected forms of a lemma (deterministic checks only): Wikidata forms (CC0) + regular rules.
Lower case (checks compare lower-cased tokens)."""

from __future__ import annotations

from wabeely.morph import wikidata

UMLAUT = {"a": "ä", "o": "ö", "u": "ü"}
SEPARABLE = ("zurück", "zusammen", "weiter", "wieder", "nach", "fest", "fort", "heim", "hin", "her", "los", "mit",
             "vor", "weg", "auf", "aus", "bei", "ein", "ab", "an", "zu", "um")


def _umlaut(w: str) -> str | None:
    """Last a/o/u (au → äu) umlauted: Haus → Häus(er), Stadt → Städt(e)."""
    for i in range(len(w) - 1, -1, -1):
        ch = w[i]
        if ch in UMLAUT:
            if ch == "u" and i > 0 and w[i - 1] == "a":
                return w[:i - 1] + "äu" + w[i + 1:]
            return w[:i] + UMLAUT[ch] + w[i + 1:]
    return None


def noun_forms(w: str) -> set[str]:
    out = {w + s for s in ("", "e", "en", "n", "s", "es", "er", "ern", "nen", "se", "ses")}
    u = _umlaut(w)
    if u:
        out |= {u + s for s in ("", "e", "en", "er", "ern")}
    if w.endswith(("um", "us")):
        out |= {w[:-2] + "en"}
    return out


def _finite(stem: str) -> set[str]:
    ends = ("e", "st", "t", "en", "et", "te", "test", "ten", "tet", "end", "est")
    out = {stem + e for e in ends}
    if stem.endswith(("t", "d")):
        out |= {stem + "e" + e for e in ("st", "t", "te", "test", "ten", "tet")}
    return out


def verb_forms(w: str) -> set[str]:
    if w.endswith(("eln", "ern")):
        stem, inf = w[:-1], w
    elif w.endswith("en"):
        stem, inf = w[:-2], w
    elif w.endswith("n"):
        stem, inf = w[:-1], w
    else:
        return {w}
    out = {inf} | _finite(stem) | {"ge" + stem + "t", "ge" + stem + "et", "ge" + stem + "en", stem + "t"}
    for p in SEPARABLE:
        if inf.startswith(p) and len(inf) - len(p) >= 3:
            base = inf[len(p):]
            bstem = stem[len(p):]
            out |= _finite(bstem) | {p + "ge" + bstem + "t", p + "zu" + base, p + "ge" + base}
            out |= wikidata.forms("de", base)                      # "ich rufe dich an": rufe ~ anrufen
            out |= {p + f for f in wikidata.forms("de", base)}
            break
    return out


def adjective_forms(w: str) -> set[str]:
    bases = {w, w + "er", w + "st", w + "est"}
    u = _umlaut(w)
    if u and len(w) <= 6:
        bases |= {u + "er", u + "st"}
    if w.endswith("e"):
        bases |= {w + "r", w + "st"}
    return {b + e for b in bases for e in ("", "e", "er", "es", "em", "en")}


def forms(lemma: str, pos: str | None = None) -> set[str]:
    w = lemma.lower()
    out = {w} | wikidata.forms("de", w)
    if pos in (None, "noun", "unknown"):
        out |= noun_forms(w)
    if pos in (None, "verb", "unknown"):
        out |= verb_forms(w)
    if pos in (None, "adjective", "adverb", "unknown"):
        out |= adjective_forms(w)
    return out
