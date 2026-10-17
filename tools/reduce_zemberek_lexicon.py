"""Zemberek Türkçe sözlüğünü (zeyrek paketinin içindeki metin sözlükleri) aday doğrulama tablosuna çevirir. API yok.

Wikidata'da Türkçe lexeme çok az (≈2.200); Türkçe lemma doğrulaması ve özel isim ayıklaması bunun yerine
Zemberek sözlüğüyle yapılır. Lisans: Zemberek Apache 2.0, zeyrek MIT — ticari kullanıma uygun, share-alike yok.

    pip install -r requirements-multilang.txt
    python tools/reduce_zemberek_lexicon.py
    → data/derived/lexicon/tr_zemberek.tsv  (lexeme_id, lemma, pos, gender, n_forms — wikidata tablosuyla aynı sütunlar)
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "derived" / "lexicon" / "tr_zemberek.tsv"
POS = {"Noun": "noun", "Adj": "adjective", "Adv": "adverb", "Conj": "conjunction", "Det": "determiner",
       "Interj": "interjection", "Num": "numeral", "Postp": "postposition", "Pron": "pronoun", "Ques": "particle",
       "Verb": "verb", "Dup": "duplication", "Punc": "punctuation"}


def resources() -> Path:
    import zeyrek  # noqa: PLC0415
    return Path(zeyrek.__file__).parent / "resources" / "tr"


def parse(line: str) -> tuple[str, str] | None:
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    m = re.match(r"^(\S+(?: \S+)*?)\s*(?:\[(.*)\])?$", line)
    if not m:
        return None
    word, attrs = m.group(1), m.group(2) or ""
    pm = re.search(r"P:\s*([A-Za-z]+)(?:,\s*([A-Za-z]+))?", attrs)
    if pm:
        pos = POS.get(pm.group(1), pm.group(1).lower())
        if pm.group(2) == "Prop":
            pos = "proper_noun"
    elif word.endswith(("mak", "mek")) and word[:1].islower():
        pos = "verb"
    else:
        pos = "noun"
    if word[:1].isupper() and pos == "noun":
        pos = "proper_noun"
    return word, pos


def main() -> int:
    res = resources()
    # non-tdk.dict also holds valid joined spellings (alçakgönüllü); wrong joins like "birgün" are split by
    # tools/build_candidates.py using Tatoeba (TR pilot 1)
    files = {"master-dictionary.dict": None, "non-tdk.dict": None, "proper.dict": "proper_noun",
             "person-names.dict": "proper_noun", "locations-tr.dict": "proper_noun",
             "proper-from-corpus.dict": "proper_noun", "abbreviations.dict": "abbreviation"}
    seen, rows = set(), []
    for name, force in files.items():
        for line in (res / name).read_text(encoding="utf-8").splitlines():
            p = parse(line)
            if not p:
                continue
            word, pos = p
            if force:
                pos = force
            if pos == "punctuation" or (word, pos) in seen:
                continue
            seen.add((word, pos))
            rows.append((f"zemberek:{name.split('.')[0]}", word, pos))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("# Zemberek Turkish lexicon (Apache 2.0, via zeyrek MIT), reduced by tools/reduce_zemberek_lexicon.py\n")
        f.write("lexeme_id\tlemma\tpos\tgender\tn_forms\n")
        for src, word, pos in rows:
            f.write(f"{src}\t{word}\t{pos}\t\t0\n")
    from collections import Counter  # noqa: PLC0415
    c = Counter(p for _, _, p in rows)
    print(f"tr: {len(rows)} madde → {OUT.relative_to(ROOT)} [{', '.join(f'{k} {v}' for k, v in c.most_common())}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
