"""Tatoeba cümlelerinden kelime sıklığı listesi (lemma bazlı).

    python tools/build_freq_tatoeba.py de es fr tr en
    → data/derived/freq/<dil>_tatoeba.tsv  (rank, lemma, count, sentences, top_forms)
    python tools/build_freq_tatoeba.py de es fr tr en --corpus commonvoice
    → data/derived/freq/<dil>_commonvoice.tsv  (Common Voice CC0 cümleleri: data/raw/commonvoice/<dil>/*.txt)

Lemmatizasyon: `simplemma` kuruluysa (MIT; pip install -r requirements-multilang.txt) lemma sayılır,
değilse kelime biçimi sayılır (dosya başlığında yazar). Tatoeba lisansı CC BY 2.0 FR; sıklık sayıları
uygulamaya gitmez, kelime seçiminde ve seviye tahmininde sinyal olarak kullanılır.
"""
from __future__ import annotations

import bz2
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
L3 = {"de": "deu", "es": "spa", "fr": "fra", "tr": "tur", "en": "eng"}
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.UNICODE)

try:
    import simplemma  # type: ignore
except ImportError:  # pragma: no cover
    simplemma = None


def lower(s: str, lang: str) -> str:
    if lang == "tr":
        s = s.replace("I", "ı").replace("İ", "i")
    return s.lower()


def tokens(text: str, lang: str) -> list[str]:
    if lang == "tr":
        # Ankara'ya → Ankara (the suffix after the apostrophe is not a word)
        text = re.sub(r"[’'][^\W\d_]+", "", text)
    elif lang in ("fr", "en", "es"):
        # l'homme → homme ; don't → don
        text = re.sub(r"[’']", " ' ", text)
    return [t for t in WORD.findall(text) if t != "'"]


def lemma(tok: str, lang: str) -> str:
    if simplemma is None:
        return tok
    try:
        return simplemma.lemmatize(tok, lang=lang)
    except Exception:  # noqa: BLE001
        return tok


def read(src: Path | list[Path]):
    if isinstance(src, list):  # Common Voice: one sentence per line, several files
        for p in src:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        yield line
        return
    with bz2.open(src, "rt", encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                yield parts[2]


def build(lang: str, corpus: str = "tatoeba") -> Path:
    l3 = L3[lang]
    if corpus == "commonvoice":
        src = sorted((ROOT / "data" / "raw" / "commonvoice" / lang).glob("*.txt"))
        if not src:
            raise SystemExit(f"data/raw/commonvoice/{lang}/*.txt yok. Önce: python tools/fetch_sources.py commonvoice --langs {lang}")
        label, src_note = f"Common Voice {lang}", f"data/raw/commonvoice/{lang}/SOURCE.json"
    else:
        src = ROOT / "data" / "raw" / "tatoeba" / l3 / f"{l3}_sentences.tsv.bz2"
        if not src.exists():
            raise SystemExit(f"{src} yok. Önce: python tools/fetch_sources.py tatoeba --langs {lang}")
        label, src_note = f"Tatoeba {l3}", f"data/raw/tatoeba/{l3}/SOURCE.json"
    # pass 1: how is each word written when it is NOT sentence-initial? (resolves "Der"/"der", keeps names capitalized)
    case = defaultdict(Counter)
    for text in read(src):
        for tok in tokens(text, lang)[1:]:
            case[lower(tok, lang)][tok] += 1

    def norm(tok: str, initial: bool) -> str:
        lo = lower(tok, lang)
        variants = case.get(lo)
        if variants:
            return variants.most_common(1)[0][0]
        return lo if initial else tok if lang == "de" else lo

    count, sents, forms = Counter(), Counter(), defaultdict(Counter)
    inner, caps = Counter(), Counter()  # non-initial occurrences / capitalized ones (proper-noun signal)
    cache: dict[str, str] = {}
    n = 0
    for text in read(src):
        n += 1
        seen = set()
        for i, tok in enumerate(tokens(text, lang)):
            t = norm(tok, i == 0)
            lm = cache.get(t)
            if lm is None:
                lm = cache[t] = lemma(t, lang)
            k = lm
            count[k] += 1
            if i:
                inner[k] += 1
                caps[k] += tok[:1].isupper()
            forms[k][lower(tok, lang)] += 1
            seen.add(k)
        for k in seen:
            sents[k] += 1
    out = ROOT / "data" / "derived" / "freq" / f"{lang}_{corpus}.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    mode = "lemma (simplemma)" if simplemma else "WORD FORM (simplemma not installed)"
    with open(out, "w", encoding="utf-8") as g:
        g.write(f"# {label}: {n} sentences; unit: {mode}; source {src_note}\n")
        g.write("# cap = share of non-initial occurrences written with a capital (non-German: ~1 = proper noun).\n")
        g.write("rank\tlemma\tcount\tsentences\ttop_forms\tcap\n")
        for r, (k, c) in enumerate(count.most_common(), 1):
            if c < 2:
                break
            top = ",".join(w for w, _ in forms[k].most_common(4))
            cap = round(caps[k] / inner[k], 2) if inner[k] else ""
            g.write(f"{r}\t{k}\t{c}\t{sents[k]}\t{top}\t{cap}\n")
    print(f"{lang}: {n} cümle, {len(count)} farklı {('lemma' if simplemma else 'biçim')} → {out.relative_to(ROOT)}")
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    corpus = "tatoeba"
    if "--corpus" in args:
        i = args.index("--corpus")
        corpus = args[i + 1]
        del args[i:i + 2]
    for lg in (args or ["de", "es", "fr", "tr"]):
        build(lg, corpus)
