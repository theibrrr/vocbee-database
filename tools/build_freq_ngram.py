"""Google Books Ngram (2020, CC BY 3.0) 1-gram dosyalarını akış halinde indirip lemma sıklığına çevirir. API yok.

Ham dosyalar diske yazılmaz (en 6,4 GB, de 6,2 GB, es 3,2 GB, fr 3,2 GB); her parça okunurken sha256'sı hesaplanır,
data/raw/ngram/<korpus>/SOURCE.json'a yazılır. Parça sonuçları data/derived/freq/ngram_parts/ altında saklanır;
kesilirse kaldığı parçadan devam eder.

    python tools/build_freq_ngram.py en de es fr          # dil başına sırayla; paralel için ayrı süreçler aç
    → data/derived/freq/<dil>_ngram.tsv  (rank, lemma, count, sentences, top_forms, cap) — build_freq_tatoeba.py ile aynı biçim

Sadece 1980 ve sonrası yıllar sayılır (güncel kullanım). POS etiketli satırlar (run_VERB) atlanır; etiketsiz toplam kullanılır.
Atıf: "Google Books Ngram Viewer" (CC BY 3.0) — uygulamanın attributions tablosuna girer.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
import zlib
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_sources import NGRAM_CORPORA, NGRAM_LICENSE, UA  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "data" / "derived" / "freq" / "ngram_parts"
MIN_YEAR = 1980
MIN_COUNT = 40  # recent occurrences; rarer forms are noise for a learner list
MAX_ROWS = 150_000  # the C1 band ends near rank ~10k; the long tail is not needed (and too big for git)
TAG = re.compile(r"_(NOUN|VERB|ADJ|ADV|PRON|DET|ADP|NUM|CONJ|PRT|X|\.|START|END)_?$")
WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)

try:
    import simplemma  # type: ignore
except ImportError:  # pragma: no cover
    simplemma = None


def lower(s: str, lang: str) -> str:
    if lang == "tr":
        s = s.replace("I", "ı").replace("İ", "i")
    return s.lower()


def stream_lines(url: str, sha):
    req = urllib.request.Request(url, headers=UA)
    d = zlib.decompressobj(31)
    buf, n = b"", 0
    with urllib.request.urlopen(req, timeout=300) as r:
        total = int(r.headers.get("Content-Length") or 0)
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            sha.update(chunk)
            n += len(chunk)
            buf += d.decompress(chunk)
            *lines, buf = buf.split(b"\n")
            for ln in lines:
                yield ln
            if total and n % (64 << 20) < (1 << 20):
                print(f"    {n / 1e6:7.0f} / {total / 1e6:.0f} MB", flush=True)
    buf += d.flush()
    if buf:
        yield buf


def do_part(lang: str, corpus: str, i: int, n: int) -> Path:
    out = PARTS / f"{lang}_{i:05d}.json"
    if out.exists():
        print(f"  var: {out.relative_to(ROOT)}")
        return out
    url = f"http://storage.googleapis.com/books/ngrams/books/20200217/{corpus}/1-{i:05d}-of-{n:05d}.gz"
    print(f"  akış: {url}", flush=True)
    sha = hashlib.sha256()
    forms: Counter = Counter()
    for raw in stream_lines(url, sha):
        line = raw.decode("utf-8", "replace")
        tab = line.find("\t")
        if tab <= 0:
            continue
        w = line[:tab]
        if TAG.search(w) or not WORD.fullmatch(w) or len(w) > 30:
            continue
        c = 0
        for ent in line[tab + 1:].split("\t"):
            y, _, rest = ent.partition(",")
            if y.isdigit() and int(y) >= MIN_YEAR:
                c += int(rest.partition(",")[0] or 0)
        if c >= MIN_COUNT:
            forms[w] += c
    PARTS.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    tmp.write_text(json.dumps(forms, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out)
    # provenance (the raw file itself is not kept)
    meta_path = ROOT / "data" / "raw" / "ngram" / corpus / "SOURCE.json"
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {"files": {}}
    meta.update(source="ngram", license=NGRAM_LICENSE,
                note="Streamed, not stored. Reduced by tools/build_freq_ngram.py (years >= 1980, untagged 1-grams).")
    meta["files"][url.rsplit("/", 1)[1]] = {
        "url": url, "sha256": sha.hexdigest(),
        "downloaded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"  {lang} parça {i + 1}/{n}: {len(forms)} biçim", flush=True)
    return out


def build(lang: str) -> Path:
    corpus, n = NGRAM_CORPORA[lang]
    forms: Counter = Counter()
    for i in range(n):
        forms.update(json.loads(do_part(lang, corpus, i, n).read_text(encoding="utf-8")))
    # case: German keeps the written case of the majority form; others count lowercase, cap = capitalized share
    by_low = defaultdict(Counter)
    for w, c in forms.items():
        by_low[lower(w, lang)][w] += c
    count, top, caps, tot = Counter(), defaultdict(Counter), Counter(), Counter()
    cache: dict[str, str] = {}
    for lo, variants in by_low.items():
        total = sum(variants.values())
        main = variants.most_common(1)[0][0] if lang == "de" else lo
        lm = cache.get(main)
        if lm is None:
            try:
                lm = simplemma.lemmatize(main, lang=lang) if simplemma else main
            except Exception:  # noqa: BLE001
                lm = main
            cache[main] = lm
        count[lm] += total
        top[lm][lo] += total
        caps[lm] += sum(c for v, c in variants.items() if v[:1].isupper())
        tot[lm] += total
    out = ROOT / "data" / "derived" / "freq" / f"{lang}_ngram.tsv"
    with open(out, "w", encoding="utf-8") as g:
        g.write(f"# Google Books Ngram 2020 {corpus} 1-grams, years >= {MIN_YEAR}, forms >= {MIN_COUNT}; "
                f"unit: lemma (simplemma); source data/raw/ngram/{corpus}/SOURCE.json\n")
        g.write("# cap = share of occurrences written with a capital (books: includes sentence-initial).\n")
        g.write("rank\tlemma\tcount\tsentences\ttop_forms\tcap\n")
        for r, (k, c) in enumerate(count.most_common(MAX_ROWS), 1):
            t = ",".join(w for w, _ in top[k].most_common(4))
            g.write(f"{r}\t{k}\t{c}\t0\t{t}\t{round(caps[k] / tot[k], 2)}\n")
    print(f"{lang}: {len(count)} lemma → {out.relative_to(ROOT)}", flush=True)
    return out


if __name__ == "__main__":
    for lg in (sys.argv[1:] or ["en", "de", "es", "fr"]):
        build(lg)
