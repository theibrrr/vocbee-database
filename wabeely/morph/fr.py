"""French inflected forms of a lemma (deterministic checks only): Wikidata forms (CC0) + regular rules
(-er / -ir / -re conjugation, gender and number). Lower case. Elision (l'eau) is handled by the tokenizer."""

from __future__ import annotations

from wabeely.morph import wikidata

_ER = ("e es ent ons ez ais ait ions iez aient ai as a âmes âtes èrent erai eras era erons erez eront erais "
       "erait erions eriez eraient é ée és ées ant")
_IR = ("is it issons issez issent issais issait issions issiez issaient îmes îtes irent irai iras ira irons "
       "irez iront irais irait irions iriez iraient i ie is ies issant isse isses")
_RE = "s t ons ez ent ais ait ions iez aient is it u ue us ues ant rai ras ra rons rez ront rais rait"


def verb_forms(w: str) -> set[str]:
    base = w
    for p in ("se ", "s'", "s’"):
        if base.startswith(p):
            base = base[len(p):]
    out = {base, w}
    if base.endswith("er") and len(base) > 3:
        stem = base[:-2]
        out |= {stem + e for e in _ER.split()}
        if stem.endswith("g"):
            out |= {stem + "eons", stem + "eais", stem + "eait", stem + "eant"}
        if stem.endswith("c"):
            out |= {stem[:-1] + "çons", stem[:-1] + "çais", stem[:-1] + "çait", stem[:-1] + "çant"}
    elif base.endswith("ir") and len(base) > 3:
        out |= {base[:-2] + e for e in _IR.split()}
    elif base.endswith("re") and len(base) > 3:
        out |= {base[:-2] + e for e in _RE.split()}
    out |= wikidata.forms("fr", base)
    return out


def nominal_forms(w: str) -> set[str]:
    out = {w, w + "s", w + "x", w + "e", w + "es"}
    if w.endswith("al"):
        out.add(w[:-2] + "aux")
    if w.endswith(("eau", "eu")):
        out.add(w + "x")
    if w.endswith("eux"):
        out |= {w[:-1] + "se", w[:-1] + "ses"}
    if w.endswith("if"):
        out |= {w[:-1] + "ve", w[:-1] + "ves"}
    if w.endswith("er"):
        out |= {w[:-2] + "ère", w[:-2] + "ères"}
    if w.endswith(("en", "on", "el")):
        out |= {w + w[-1] + "e", w + w[-1] + "es"}
    return out


def forms(lemma: str, pos: str | None = None) -> set[str]:
    w = lemma.lower()
    out = {w} | wikidata.forms("fr", w)
    if pos in (None, "verb", "unknown"):
        out |= verb_forms(w)
    if pos != "verb":
        out |= nominal_forms(w)
    return out
