"""Çok dilli kaynakları indirir: data/raw/<kaynak>/ altına dosya + SOURCE.json (url, tarih, sha256, lisans).

Kaynak seçimi ve lisans değerlendirmesi: docs/findings/multilang_sources_2026-10-15.md

    python tools/fetch_sources.py --list                 # kaynakları ve boyutları göster
    python tools/fetch_sources.py tatoeba unimorph       # küçük kaynaklar (~100 MB)
    python tools/fetch_sources.py wiktextract --langs de es tr    # büyük (de 294 MB, es 98 MB, tr 42 MB, fr 703 MB)
    python tools/fetch_sources.py a1                     # A1 geliştirme fazı listeleri (karar 57; ticari değil, DEV ONLY)
    python tools/fetch_sources.py all

Var olan dosyayı tekrar indirmez (--force ile indirir). Büyük ham dosyalar git'e girmez (.gitignore);
SOURCE.json dosyaları girer, böylece aynı sürüm sha256 ile doğrulanabilir.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UA = {"User-Agent": "vocbee-database/0.1 (language-learning content pipeline)"}

LANGS3 = {"de": "deu", "es": "spa", "fr": "fra", "tr": "tur", "en": "eng"}

TATOEBA_LICENSE = ("CC BY 2.0 FR (some sentences CC0 1.0). Attribution: Tatoeba (https://tatoeba.org), "
                   "sentence authors listed per sentence in the detailed export.")
UNIMORPH_LICENSE = "CC BY-SA 3.0 (UniMorph, https://unimorph.github.io). Build-time checks only; not shipped in content.db."
WIKTEXTRACT_LICENSE = ("Wiktionary content: CC BY-SA 3.0/4.0 and GFDL; extraction by wiktextract/kaikki.org (Tatu Ylonen). "
                       "Build-time checks only (gender, forms); not shipped verbatim in content.db.")


COMMONVOICE_LICENSE = ("CC0 1.0 (Mozilla Common Voice sentence text, server/data/<lang>; repo README + data/en/LICENSE). "
                       "wiki.*.txt = Wikipedia sentences extracted by cv-sentence-extractor (max 3 per article, Mozilla "
                       "legal vetting, released as CC0). europarl-*.txt is NOT CC0 and is not downloaded.")
WIKIDATA_LICENSE = ("CC0 1.0 (Wikidata structured data incl. the Lexeme namespace, "
                    "https://www.wikidata.org/wiki/Wikidata:Licensing). No attribution required.")
NGRAM_LICENSE = ("CC BY 3.0 Unported (Google Books Ngram Viewer datasets, version 20200217; "
                 "https://storage.googleapis.com/books/ngrams/books/datasetsv3.html). Attribution: Google Books Ngram Viewer.")

# Common Voice: only files whose license is the blanket CC0 (user submissions + Wikipedia extractor).
COMMONVOICE_FILES = {
    "de": ["sentence-collector.txt", "wiki.de.txt", "wiki.de.rerun-2022-01.txt", "wiki.de.rerun-2022-08.txt"],
    "es": ["sentence-collector.txt", "wiki.es.txt"],
    "fr": ["sentence-collector.txt", "wiki-1.fr.txt", "wiki-2.fr.txt"],
    "tr": ["sentence-collector.txt", "wiki.tr.txt"],
    "en": ["sentence-collector.txt", "wiki.en.txt", "wiki.en.rerun-2021-11.txt"],
}
NGRAM_CORPORA = {"de": ("ger", 8), "es": ("spa", 3), "fr": ("fre", 6), "en": ("eng", 24)}  # 1-gram shard counts

DEV_ONLY = ("DEV ONLY (karar 57): geliştirme fazında referans; telifli ya da ticari olmayan lisanslı. "
            "Yayından önce lisanslı kaynakla değiştirilmeli ya da izin alınmalı.")

A1_SOURCES = [
    dict(group="a1", lang="de", dir="a1/de", file="goethe_A1_SD1_Wortliste.pdf",
         url="https://www.goethe.de/pro/relaunch/prf/ca/A1_SD1_Wortliste_02.pdf",
         license="(c) Goethe-Institut / telc. " + DEV_ONLY,
         note="Start Deutsch 1 (A1) word list, ~650 words, nouns with article + plural, example sentences."),
    dict(group="a1", lang="de", dir="a1/de", page="https://cental.uclouvain.be/cefrlex/daflex/download/",
         license="DAFlex (CEFRLex), CC BY-NC-SA 4.0. " + DEV_ONLY,
         note="DAFlex: lemma, POS, frequency per CEFR level (A1..C2) from graded textbooks."),
    dict(group="a1", lang="fr", dir="a1/fr", file="FLELex_TreeTagger.txt",
         url="https://huggingface.co/datasets/FrancophonIA/FLELex/resolve/main/FLELex_TreeTagger.txt",
         license="FLELex (CEFRLex), CC BY-NC-SA 4.0. " + DEV_ONLY,
         note="FLELex-TT: lemma, POS, frequency per CEFR level (A1..C2). Mirror of cental.uclouvain.be."),
    dict(group="a1", lang="fr", dir="a1/fr", page="https://cental.uclouvain.be/cefrlex/flelex/download/",
         license="FLELex (CEFRLex), CC BY-NC-SA 4.0. " + DEV_ONLY,
         note="Official FLELex download page (all files linked there)."),
    dict(group="a1", lang="es", dir="a1/es", page="https://cental.uclouvain.be/cefrlex/elelex/download/",
         license="ELELex (CEFRLex), CC BY-NC-SA 4.0. " + DEV_ONLY,
         note="ELELex: lemma, POS, frequency per CEFR level (A1..C1) from graded textbooks."),
    dict(group="a1", lang="tr", dir="a1/tr", file="ocr_gcse_turkish_vocabulary.pdf",
         url="https://www.ocr.org.uk/images/71587-alphabetical-vocabulary-list-for-2013-papers.pdf",
         license="(c) OCR 2011. " + DEV_ONLY,
         note="GCSE Turkish vocabulary list (school level ~A1–A2), ~850 Turkish–English pairs, alphabetical."),
    dict(group="a1", lang="tr", dir="a1/tr", page="https://thelernen.org/en/turkish/level/a1",
         license="(c) TheLernen, all rights reserved. " + DEV_ONLY,
         note="722 Turkish A1 words with frequency rank, POS, English (Anki CSV link on the page)."),
]


def sources(langs: list[str]) -> list[dict]:
    out = [s for s in A1_SOURCES if s["lang"] in langs]
    out.append(dict(group="wikidata", dir="wikidata", file="latest-lexemes.json.gz",
                    url="https://dumps.wikimedia.org/wikidatawiki/entities/latest-lexemes.json.gz",
                    license=WIKIDATA_LICENSE,
                    note="All Wikidata lexemes (~650 MB gz): lemma, lexical category, gender, forms. "
                         "Reduce with tools/reduce_wikidata_lexemes.py; the .gz can then be deleted."))
    for l in langs:
        for name in COMMONVOICE_FILES.get(l, []):
            out.append(dict(group="commonvoice", dir=f"commonvoice/{l}", file=name,
                            url=f"https://raw.githubusercontent.com/common-voice/common-voice/main/server/data/{l}/{name}",
                            license=COMMONVOICE_LICENSE,
                            note="One sentence per line. Used only as a frequency signal (not shipped)."))
        if l in NGRAM_CORPORA:
            c, n = NGRAM_CORPORA[l]
            for i in range(n):
                out.append(dict(group="ngram", dir=f"ngram/{c}", file=f"1-{i:05d}-of-{n:05d}.gz",
                                url=f"http://storage.googleapis.com/books/ngrams/books/20200217/{c}/1-{i:05d}-of-{n:05d}.gz",
                                license=NGRAM_LICENSE,
                                note="Google Books 1-grams (word_POS<TAB>year,count,volumes...). Large: "
                                     "de 6.2 GB, es 3.2 GB, fr 3.2 GB, en 6.4 GB. Not stored: tools/build_freq_ngram.py streams and reduces it."))
    for l in langs:
        l3 = LANGS3[l]
        base = f"https://downloads.tatoeba.org/exports/per_language/{l3}"
        out.append(dict(group="tatoeba", dir=f"tatoeba/{l3}", file=f"{l3}_sentences.tsv.bz2",
                        url=f"{base}/{l3}_sentences.tsv.bz2", license=TATOEBA_LICENSE,
                        note="Sentence id, lang, text. Used to compute everyday word frequency (lemma counts)."))
        if l != "en":
            out.append(dict(group="tatoeba", dir=f"tatoeba/{l3}", file=f"eng-{l3}_links.tsv.bz2",
                            url=f"https://downloads.tatoeba.org/exports/per_language/eng/eng-{l3}_links.tsv.bz2",
                            license=TATOEBA_LICENSE,
                            note="EN sentence id -> translation id. Optional: check translations against real parallel sentences."))
            out.append(dict(group="unimorph", dir=f"unimorph/{l3}", file=f"{l3}-master.zip",
                            url=f"https://codeload.github.com/unimorph/{l3}/zip/refs/heads/master",
                            alt_url=f"https://codeload.github.com/unimorph/{l3}/zip/refs/heads/main",
                            license=UNIMORPH_LICENSE,
                            note="lemma <TAB> form <TAB> features. Inflection tables for cloze / word-family checks."))
            out.append(dict(group="wiktextract", dir=f"wiktextract/{l}", file=f"{l}-extract.jsonl.gz",
                            url=f"https://kaikki.org/dictionary/downloads/{l}/{l}-extract.jsonl.gz",
                            license=WIKTEXTRACT_LICENSE,
                            note=f"{l}.wiktionary.org extract (JSONL, one entry per line): pos, gender tags, forms. "
                                 "Reduce with tools/reduce_wiktextract.py; the .gz can then be deleted."))
    return out


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


FILE_EXT = (".csv", ".tsv", ".txt", ".zip", ".xlsx", ".xls", ".gz")


def fetch_page(src: dict, force: bool) -> None:
    """Download every data file linked from a download page (links are not stable, so we scrape)."""
    import re
    from urllib.parse import urljoin
    req = urllib.request.Request(src["page"], headers=UA)
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    links = sorted({urljoin(src["page"], h) for h in re.findall(r'href=["\']([^"\']+)["\']', html)
                    if h.lower().split("?")[0].endswith(FILE_EXT)})
    if not links:
        raise RuntimeError(f"no data file links on {src['page']} (form/login? download manually into data/raw/{src['dir']}/)")
    for url in links:
        name = url.split("?")[0].rstrip("/").split("/")[-1]
        fetch({**src, "file": name, "url": url, "note": src["note"] + f" (linked from {src['page']})"}, force)


def fetch(src: dict, force: bool) -> None:
    if src.get("page") and not src.get("url"):
        return fetch_page(src, force)
    d = RAW / src["dir"]
    d.mkdir(parents=True, exist_ok=True)
    dst = d / src["file"]
    if dst.exists() and not force:
        print(f"  var: {dst.relative_to(ROOT)}")
    else:
        tmp = dst.with_suffix(dst.suffix + ".part")
        urls = [src["url"]] + ([src["alt_url"]] if src.get("alt_url") else [])
        for i, url in enumerate(urls):
            try:
                print(f"  indiriliyor: {url}")
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
                    total, n = int(r.headers.get("Content-Length") or 0), 0
                    for chunk in iter(lambda: r.read(1 << 20), b""):
                        f.write(chunk)
                        n += len(chunk)
                        if total:
                            print(f"\r    {n / 1e6:7.1f} / {total / 1e6:.1f} MB", end="", flush=True)
                print()
                tmp.replace(dst)
                src = {**src, "url": url}
                break
            except Exception as e:  # noqa: BLE001
                print(f"    hata: {e}")
                if tmp.exists():
                    tmp.unlink()
                if i == len(urls) - 1:
                    raise
    meta_path = d / "SOURCE.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {"files": {}}
    if src["file"] in meta["files"] and meta["files"][src["file"]].get("bytes") == dst.stat().st_size and not force:
        return
    meta["source"] = src["group"]
    meta["license"] = src["license"]
    meta["files"][src["file"]] = {
        "url": src["url"], "note": src["note"], "bytes": dst.stat().st_size, "sha256": sha256(dst),
        "downloaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("groups", nargs="*", help="a1 tatoeba commonvoice wikidata ngram unimorph wiktextract | all (all = ngram hariç)")
    ap.add_argument("--langs", nargs="+", default=["tr", "de", "es", "fr", "en"])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    srcs = sources(a.langs)
    if a.list or not a.groups:
        for s in srcs:
            print(f"{s['group']:12} {s['dir'] + '/' + s.get('file', '(page)'):48} {s.get('url') or s['page']}")
        print("\nBoyutlar (2026-10): tatoeba ~5–35 MB/dil, unimorph ~5–60 MB/dil, "
              "wiktextract de 294 MB, es 98 MB, fr 703 MB, tr 42 MB (gz).")
        return 0
    groups = {"a1", "tatoeba", "unimorph", "wiktextract", "commonvoice", "wikidata"} if "all" in a.groups else set(a.groups)
    failed = []
    for s in srcs:
        if s["group"] in groups:
            try:
                fetch(s, a.force)
            except Exception as e:  # noqa: BLE001
                failed.append((s.get("url") or s.get("page"), str(e)))
    for u, e in failed:
        print(f"BAŞARISIZ: {u}: {e}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
