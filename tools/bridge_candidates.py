"""Kavram köprüsü: İngilizce anlamlardan (seviyeleriyle) yeni hedef diller için aday kelime listesi çıkarır. API yok.

Kaynaklar:
  * build/pipeline_v2.db → sense_candidates.fingerprint: her onaylı anlam için iki modelin tr/de/es/fr tek kelime
    karşılığı (senses_propose.v5). DE/ES/FR/TR için ilk aday listesi buradan gelir.
  * dist/content.db → translations: ana dil çevirileri (şimdilik sadece tr; birincil + alternatifler).

    python tools/bridge_candidates.py                      # tr de es fr
    python tools/bridge_candidates.py --langs tr --no-pipeline   # sadece content.db (pipeline DB yoksa)
    → data/derived/bridge/<dil>_from_en.tsv

Sütunlar: lemma, min_cefr (anlamların en düşük seviyesi = miras alınan seviye), n_senses, levels,
single_word, letters, game_len (3–7 harf, tek kelime), sources (fp = parmak izi, tr1 = birincil çeviri, tr2 = alternatif),
en_senses (en fazla 6 İngilizce anlam: lemma:sense_key@seviye).
Bu liste son karar DEĞİL: hedef dilin kendi sıklık listesiyle (tools/build_freq_tatoeba.py) birleştirilip
anlam aşamasında iki modelin oyuyla kesinleşir (docs/findings/multilang_sources_2026-10-15.md).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]


def norm(word: str, lang: str) -> str:
    w = word.strip()
    if lang == "de":
        return w  # German nouns keep their capital
    if lang == "tr":
        w = w.replace("I", "ı").replace("İ", "i")
    return w.lower()


def add(acc, lang, word, cefr, en, src):
    if not word or not word.strip():
        return
    k = norm(word, lang)
    e = acc[lang][k]
    e["levels"][cefr] += 1
    e["en"].append((LEVELS.index(cefr) if cefr in LEVELS else 9, en))
    e["src"].add(src)


def from_pipeline(db: Path, langs, acc) -> int:
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    n = 0
    for lemma, key, cefr, fp in c.execute(
            "SELECT w.lemma, s.sense_key, s.cefr, sc.fingerprint FROM senses s JOIN words w USING(word_id) "
            "JOIN sense_candidates sc ON sc.candidate_id = s.candidate_id WHERE sc.fingerprint IS NOT NULL"):
        try:
            d = json.loads(fp) or {}
        except json.JSONDecodeError:
            continue
        n += 1
        for lang in langs:
            for word in d.get(lang) or []:
                add(acc, lang, word, cefr, f"{lemma}:{key}@{cefr}", "fp")
    return n


def from_content(db: Path, langs, acc) -> int:
    c = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
    n = 0
    for lemma, key, cefr, nat, rank, text in c.execute(
            "SELECT w.lemma, s.sense_key, s.cefr, t.native_lang, t.rank, t.text FROM translations t "
            "JOIN senses s USING(sense_id) JOIN words w USING(word_id)"):
        if nat in langs:
            n += 1
            add(acc, nat, text, cefr, f"{lemma}:{key}@{cefr}", f"{nat}1" if rank == 1 else f"{nat}2")
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", nargs="+", default=["tr", "de", "es", "fr"])
    ap.add_argument("--pipeline", default=str(ROOT / "build" / "pipeline_v2.db"))
    ap.add_argument("--content", default=str(ROOT / "dist" / "content.db"))
    ap.add_argument("--no-pipeline", action="store_true")
    a = ap.parse_args()
    acc = {l: defaultdict(lambda: {"levels": defaultdict(int), "en": [], "src": set()}) for l in a.langs}
    if not a.no_pipeline:
        if Path(a.pipeline).exists():
            print(f"pipeline parmak izleri: {from_pipeline(Path(a.pipeline), a.langs, acc)} anlam")
        else:
            print(f"{a.pipeline} yok; sadece content.db kullanılıyor")
    if Path(a.content).exists():
        print(f"content.db çevirileri: {from_content(Path(a.content), a.langs, acc)} satır")
    out_dir = ROOT / "data" / "derived" / "bridge"
    out_dir.mkdir(parents=True, exist_ok=True)
    for lang in a.langs:
        rows = []
        for k, e in acc[lang].items():
            lv = sorted(e["levels"], key=lambda x: LEVELS.index(x) if x in LEVELS else 9)
            single = " " not in k
            letters = len(k.replace("-", "")) if single else 0
            rows.append((LEVELS.index(lv[0]) if lv[0] in LEVELS else 9, -sum(e["levels"].values()), k, {
                "min_cefr": lv[0], "n_senses": sum(e["levels"].values()),
                "levels": ",".join(f"{x}:{e['levels'][x]}" for x in lv),
                "single_word": int(single), "letters": letters, "game_len": int(single and 3 <= letters <= 7),
                "sources": ",".join(sorted(e["src"])),
                "en_senses": " | ".join(x for _, x in sorted(e["en"])[:6])}))
        rows.sort()
        out = out_dir / f"{lang}_from_en.tsv"
        cols = ["min_cefr", "n_senses", "levels", "single_word", "letters", "game_len", "sources", "en_senses"]
        with open(out, "w", encoding="utf-8") as f:
            f.write("# Concept bridge EN -> " + lang + ": candidate lemmas with inherited CEFR (generated by tools/bridge_candidates.py)\n")
            f.write("lemma\t" + "\t".join(cols) + "\n")
            for _, _, k, r in rows:
                f.write(k + "\t" + "\t".join(str(r[c]) for c in cols) + "\n")
        by = defaultdict(int)
        for _, _, _, r in rows:
            by[r["min_cefr"]] += 1
        print(f"{lang}: {len(rows)} aday ({', '.join(f'{k} {v}' for k, v in sorted(by.items()))}); "
              f"oyuna uygun uzunlukta tek kelime: {sum(r['game_len'] for *_, r in rows)} → {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
