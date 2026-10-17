"""Lisanslı derlemlerden (Tatoeba CC BY, Common Voice CC0) dilbilgisi kanıtı: isim cinsiyeti ve ES dönüşlü fiiller. API yok.

Wikidata'nın cinsiyet kaydı bazen yanlış (razón m, homosexualité m). Artikel sayımı bağımsız bir kontrol verir:
  ES: el/un/este/ese/aquel/del/al + isim → m ; la/una/esta/esa/aquella + isim → f
  FR: le/un/ce/cet/du/au + isim → m ; la/une/cette + isim → f   (l' ve çoğul artikeller sayılmaz)
ES dönüşlü fiiller: me/te/se/nos/os + fiil ya da -se/-me/-te ile biten mastar/ulaç (jactarse, jactándose).

    python tools/corpus_grammar.py es fr
    → data/derived/grammar/<dil>_gender.tsv      (form, m, f) — tekil yüzey biçimi = lemma
      data/derived/grammar/es_reflexive.tsv      (lemma, reflexive, total)
"""
from __future__ import annotations

import bz2
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "derived" / "grammar"
L3 = {"es": "spa", "fr": "fra"}
ARTICLES = {
    "es": {"el": "m", "un": "m", "este": "m", "ese": "m", "aquel": "m", "del": "m", "al": "m",
           "la": "f", "una": "f", "esta": "f", "esa": "f", "aquella": "f"},
    "fr": {"le": "m", "un": "m", "ce": "m", "cet": "m", "du": "m", "au": "m",
           "la": "f", "une": "f", "cette": "f"},
}
CLITIC = {"me", "te", "se", "nos", "os"}
EL_AMBIGUOUS = {"el", "un", "del", "al"}
WORD = re.compile(r"[^\W\d_]+", re.UNICODE)

import simplemma  # noqa: E402


def sentences(lang: str):
    t = ROOT / "data" / "raw" / "tatoeba" / L3[lang] / f"{L3[lang]}_sentences.tsv.bz2"
    if t.exists():
        with bz2.open(t, "rt", encoding="utf-8") as f:
            for line in f:
                p = line.rstrip("\n").split("\t")
                if len(p) >= 3:
                    yield p[2]
    for p in sorted((ROOT / "data" / "raw" / "commonvoice" / lang).glob("*.txt")):
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                yield line.strip()


def build(lang: str) -> None:
    art = ARTICLES[lang]
    gen: dict[str, Counter] = {}
    refl, total = Counter(), Counter()
    cache: dict[str, str] = {}

    def lem(w: str) -> str:
        v = cache.get(w)
        if v is None:
            try:
                v = simplemma.lemmatize(w, lang=lang)
            except Exception:  # noqa: BLE001
                v = w
            cache[w] = v
        return v

    for s in sentences(lang):
        toks = [t.lower() for t in WORD.findall(s.replace("'", " ").replace("’", " "))]
        for i in range(1, len(toks)):
            g = art.get(toks[i - 1])
            if g:
                if lang == "es" and toks[i - 1] in EL_AMBIGUOUS and toks[i][:1] in "aáh":
                    g = "el"  # el agua, un hacha: feminine nouns with stressed a- take el/un → counted apart
                # surface form, not lemma: simplemma folds hermana into hermano
                gen.setdefault(toks[i], Counter())[g] += 1
        if lang == "es":
            for i, t in enumerate(toks):
                if t.endswith(("arse", "erse", "irse", "ándose", "iéndose")):
                    base = lem(t)
                    if base.endswith(("ar", "er", "ir")):
                        refl[base] += 1
                        total[base] += 1
                    continue
                v = lem(t)
                if v.endswith(("ar", "er", "ir")) and v != t or t.endswith(("ar", "er", "ir")):
                    total[v] += 1
                    if i and toks[i - 1] in CLITIC:
                        refl[v] += 1
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{lang}_gender.tsv", "w", encoding="utf-8") as f:
        f.write("# Article-noun counts from Tatoeba + Common Voice (tools/corpus_grammar.py). el = el/un/del/al "
                "before a-/h- (ES): masculine unless the word also takes la/una\nlemma\tm\tf\tel\n")
        for k, c in sorted(gen.items(), key=lambda kv: -sum(kv[1].values())):
            if sum(c.values()) >= 3:
                f.write(f"{k}\t{c['m']}\t{c['f']}\t{c['el']}\n")
    print(f"{lang}: {len(gen)} isim lemması (artikel kanıtı)")
    if lang == "es":
        with open(OUT / "es_reflexive.tsv", "w", encoding="utf-8") as f:
            f.write("# Reflexive use of Spanish verbs (clitic before the verb or -se/-ndose form)\nlemma\treflexive\ttotal\n")
            for k, n in total.most_common():
                if n >= 5:
                    f.write(f"{k}\t{refl[k]}\t{n}\n")
        print(f"es: {sum(1 for n in total.values() if n >= 5)} fiil (dönüşlü kanıtı)")


if __name__ == "__main__":
    for lg in sys.argv[1:] or ["es", "fr"]:
        build(lg)
