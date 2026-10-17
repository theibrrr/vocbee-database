"""Wikidata Lexeme dökümünü (CC0) dil başına küçük tablolara indirger. API yok.

    python tools/fetch_sources.py wikidata                  # data/raw/wikidata/latest-lexemes.json.gz (~650 MB)
    python tools/reduce_wikidata_lexemes.py                 # en de es fr tr
    → data/derived/wikidata/<dil>_lexemes.tsv   (lexeme_id, lemma, pos, gender, n_forms)
      data/derived/wikidata/<dil>_forms.tsv     (form, lemma, pos) — çekimli biçim → lemma

Kullanım: aday listesinde lemma doğrulama (sözlükte var mı, sözcük türü), özel isim ayıklama (lexical category
"proper noun"), çekimli biçim tespiti (biçim başka bir lemmanın çekimi mi) ve DE/ES/FR isim cinsiyeti.
Lisans CC0: türetilmiş tablolar git'e girebilir ve content.db'ye kopyalanabilir (atıf gerekmez).
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "wikidata" / "latest-lexemes.json.gz"
OUT = ROOT / "data" / "derived" / "wikidata"

LANG_Q = {"Q1860": "en", "Q188": "de", "Q1321": "es", "Q150": "fr", "Q256": "tr"}
POS_Q = {
    "Q1084": "noun", "Q147276": "proper_noun", "Q24905": "verb", "Q34698": "adjective", "Q380057": "adverb",
    "Q4833830": "preposition", "Q36224": "pronoun", "Q576271": "determiner", "Q36484": "conjunction",
    "Q83034": "interjection", "Q63116": "numeral", "Q184511": "particle", "Q187931": "phrase",
    "Q102047": "suffix", "Q134830": "prefix", "Q62155": "affix", "Q2361341": "article", "Q103184": "article",
    "Q1478451": "postposition", "Q1401131": "noun_phrase", "Q184943": "idiom", "Q35102": "proverb",
    "Q102786": "abbreviation", "Q918270": "initialism", "Q17451": "acronym", "Q10319520": "contraction",
    "Q12143": "abbreviation",
}
GENDER_Q = {"Q499327": "m", "Q1775415": "f", "Q1775461": "n", "Q1305037": "c"}


def lemma_of(e: dict, lang: str) -> str | None:
    lm = e.get("lemmas") or {}
    if lang in lm:
        return lm[lang]["value"]
    for k, v in lm.items():  # de-ch, es-419 …
        if k.split("-")[0] == lang:
            return v["value"]
    return None


def genders(e: dict) -> str:
    out = []
    for c in (e.get("claims") or {}).get("P5185", []):
        try:
            g = GENDER_Q.get(c["mainsnak"]["datavalue"]["value"]["id"])
        except (KeyError, TypeError):
            g = None
        if g and g not in out:
            out.append(g)
    return ",".join(out)


def main() -> int:
    if not SRC.exists():
        raise SystemExit(f"{SRC} yok. Önce: python tools/fetch_sources.py wikidata")
    want = set(sys.argv[1:] or ["en", "de", "es", "fr", "tr"])
    OUT.mkdir(parents=True, exist_ok=True)
    lex = {l: open(OUT / f"{l}_lexemes.tsv", "w", encoding="utf-8") for l in want}
    frm = {l: open(OUT / f"{l}_forms.tsv", "w", encoding="utf-8") for l in want}
    for l in want:
        lex[l].write("# Wikidata lexemes (CC0), reduced by tools/reduce_wikidata_lexemes.py\n"
                     "lexeme_id\tlemma\tpos\tgender\tn_forms\n")
        frm[l].write("# Wikidata lexeme forms (CC0): inflected form -> lemma\nform\tlemma\tpos\n")
    n, kept, cats = 0, Counter(), Counter()
    with gzip.open(SRC, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip().rstrip(",")
            if not line.startswith("{"):
                continue
            n += 1
            e = json.loads(line)
            lang = LANG_Q.get(e.get("language"))
            if lang not in want:
                continue
            lemma = lemma_of(e, lang)
            if not lemma:
                continue
            pos = POS_Q.get(e.get("lexicalCategory"), "other:" + str(e.get("lexicalCategory")))
            cats[(lang, pos)] += 1
            forms = set()
            for fo in e.get("forms") or []:
                for k, v in (fo.get("representations") or {}).items():
                    if k.split("-")[0] == lang and v["value"] != lemma:
                        forms.add(v["value"])
            lex[lang].write(f"{e['id']}\t{lemma}\t{pos}\t{genders(e)}\t{len(forms)}\n")
            for fv in sorted(forms):
                frm[lang].write(f"{fv}\t{lemma}\t{pos}\n")
            kept[lang] += 1
            if n % 200000 == 0:
                print(f"  {n} lexemes okundu", flush=True)
    for fh in [*lex.values(), *frm.values()]:
        fh.close()
    print(f"{n} lexeme okundu")
    for l in sorted(want):
        top = ", ".join(f"{p} {c}" for (lg, p), c in cats.most_common() if lg == l and not p.startswith("other"))[:300]
        print(f"{l}: {kept[l]} lexeme → {(OUT / f'{l}_lexemes.tsv').relative_to(ROOT)}  [{top}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
