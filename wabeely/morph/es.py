"""Spanish inflected forms of a lemma (deterministic checks only): Wikidata forms (CC0) + regular rules
(-ar/-er/-ir conjugation, enclitic pronouns, gender and number). Lower case."""

from __future__ import annotations

from wabeely.morph import wikidata

CLITICS = ("me", "te", "se", "lo", "la", "le", "nos", "os", "los", "las", "les")

_ENDINGS = {
    "ar": "o as a amos áis an é aste ó asteis aron aba abas ábamos abais aban e es emos éis en ara aras áramos "
          "arais aran ase ases ásemos aseis asen ando ado ada ados adas ad",
    "er": "o es e emos éis en í iste ió imos isteis ieron ía ías íamos íais ían a as amos áis an iera ieras "
          "iéramos ierais ieran iese ieses iésemos ieseis iesen iendo ido ida idos idas ed",
    "ir": "o es e imos ís en í iste ió isteis ieron ía ías íamos íais ían a as amos áis an iera ieras iéramos "
          "ierais ieran iese ieses iésemos ieseis iesen iendo ido ida idos idas id",
}
_FUT = "é ás á emos éis án ía ías íamos íais ían"


def verb_forms(w: str) -> set[str]:
    reflexive = w.endswith("se") and w[:-2].endswith(("ar", "er", "ir"))
    inf = w[:-2] if reflexive else w
    if not inf.endswith(("ar", "er", "ir")) or len(inf) < 3:
        return {w}
    stem, cls = inf[:-2], inf[-2:]
    out = {inf, inf + "se"} | {stem + e for e in _ENDINGS[cls].split()} | {inf + e for e in _FUT.split()}
    # enclitics: llamarse, comerlo, comiéndolo
    out |= {inf + c for c in CLITICS}
    ger = stem + ("ando" if cls == "ar" else "iendo")
    ger_acc = stem + ("ándo" if cls == "ar" else "iéndo")
    out |= {ger_acc + c for c in CLITICS} | {ger}
    out |= wikidata.forms("es", inf)
    return out


def nominal_forms(w: str) -> set[str]:
    out = {w, w + "s", w + "es"}
    if w.endswith("z"):
        out.add(w[:-1] + "ces")
    if w.endswith("o"):
        out |= {w[:-1] + "a", w[:-1] + "os", w[:-1] + "as"}
    if w.endswith(("or", "ón", "és", "ín")):
        base = w.replace("ón", "on").replace("és", "es").replace("ín", "in") if w[-2] in "óéí" else w
        out |= {base + "a", base + "as", base + "es"}
    return out


def forms(lemma: str, pos: str | None = None) -> set[str]:
    w = lemma.lower()
    out = {w} | wikidata.forms("es", w)
    if pos in (None, "verb", "unknown"):
        out |= verb_forms(w)
    if pos != "verb":
        out |= nominal_forms(w)
    return out
