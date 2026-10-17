"""Büyük wiktextract dökümünü (kaikki.org, <dil>-extract.jsonl.gz) küçük bir dosyaya indirger.

Sadece hedef dilin maddeleri; her satırda: word, pos, gender (m/f/n/c, varsa), tags, forms (form + etiketler).
Format sürümden sürüme değişebildiği için alanlar savunmacı okunur; bilinmeyen alanlar atlanır.

    python tools/reduce_wiktextract.py de          # data/raw/wiktextract/de/de-extract.jsonl.gz
                                                   # → data/derived/wiktextract/de_lexicon.jsonl.gz
    python tools/reduce_wiktextract.py tr --keep-raw

Çıktı derleme sırasında kontrol için kullanılır (artikel/cinsiyet, çekimler); content.db'ye kopyalanmaz.
"""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

GENDER_TAGS = {
    "masculine": "m", "feminine": "f", "neuter": "n", "common": "c",
    "maskulinum": "m", "femininum": "f", "neutrum": "n",
    "masculin": "m", "féminin": "f", "masculino": "m", "femenino": "f",
}
KEEP_TAGS = {"plural", "singular", "nominative", "genitive", "dative", "accusative", "past", "present",
             "participle", "past-participle", "infinitive", "comparative", "superlative", "first-person",
             "second-person", "third-person", "indicative", "subjunctive", "imperative", "preterite",
             "feminine", "masculine", "neuter"}


def tags_of(x) -> list[str]:
    t = x.get("tags") or []
    return [str(v).lower() for v in t if isinstance(v, (str, int))]


def gender_of(entry: dict) -> str:
    seen = []
    pools = [tags_of(entry)]
    for k in ("head_templates", "senses"):
        for item in entry.get(k) or []:
            if isinstance(item, dict):
                pools.append(tags_of(item))
    if isinstance(entry.get("genders"), list):
        pools.append([str(g).lower() for g in entry["genders"]])
    if isinstance(entry.get("gender"), str):
        pools.append([entry["gender"].lower()])
    for pool in pools:
        for t in pool:
            g = GENDER_TAGS.get(t)
            if g and g not in seen:
                seen.append(g)
    return "".join(seen)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("lang", help="iki harfli kod: de es fr tr")
    ap.add_argument("--src")
    ap.add_argument("--out")
    ap.add_argument("--max-forms", type=int, default=60)
    ap.add_argument("--keep-raw", action="store_true", help="ham .gz dosyasını silme (varsayılan da silmez; bilgi amaçlı)")
    a = ap.parse_args()
    src = Path(a.src) if a.src else ROOT / "data" / "raw" / "wiktextract" / a.lang / f"{a.lang}-extract.jsonl.gz"
    out = Path(a.out) if a.out else ROOT / "data" / "derived" / "wiktextract" / f"{a.lang}_lexicon.jsonl.gz"
    if not src.exists():
        print(f"{src} yok. Önce: python tools/fetch_sources.py wiktextract --langs {a.lang}")
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    n_in = n_out = 0
    pos_c, gen_c = Counter(), Counter()
    opener = gzip.open if src.suffix == ".gz" else open
    with opener(src, "rt", encoding="utf-8") as f, gzip.open(out, "wt", encoding="utf-8") as g:
        for line in f:
            n_in += 1
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            lc = e.get("lang_code") or e.get("lang")
            if lc not in (a.lang, {"de": "German", "es": "Spanish", "fr": "French", "tr": "Turkish"}.get(a.lang)):
                continue
            word = e.get("word")
            if not word or " " in word.strip():
                continue
            forms = []
            for fm in e.get("forms") or []:
                if not isinstance(fm, dict) or not fm.get("form"):
                    continue
                ft = [t for t in tags_of(fm) if t in KEEP_TAGS]
                forms.append([fm["form"], ft])
                if len(forms) >= a.max_forms:
                    break
            rec = {"word": word, "pos": e.get("pos") or "", "gender": gender_of(e),
                   "tags": [t for t in tags_of(e) if t in KEEP_TAGS or t in GENDER_TAGS][:10], "forms": forms}
            g.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n_out += 1
            pos_c[rec["pos"]] += 1
            if rec["gender"]:
                gen_c[rec["gender"]] += 1
    print(f"{n_in} satır okundu → {n_out} madde ({a.lang}) → {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    print("POS:", dict(pos_c.most_common(8)))
    print("cinsiyet:", dict(gen_c.most_common(6)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
