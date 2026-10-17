"""Pilot word lists for the new targets (task 2 / G5, decision 63). API yok.

~90 words per target, stratified by anchor level (A1–C1, 18 each):
  * 7 polysemous bridge words (most English senses in the concept bridge — bank / light / match type),
  * 6 other bridge words, 3 frequency-only words (language-specific: doch, ça, birbiri),
  * 2 multiword expressions where the list has them (tr yardım etmek), otherwise bridge words.
Words used in the prompt examples (decision 62) are never picked, so a pilot cannot be flattered by them.

    python tools/make_pilot_lists.py tr de es fr
    → data/pilot/pilot_words_<lang>.txt   (config targets.<lang>.pilot_list)
"""
from __future__ import annotations

import csv
import random
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ["A1", "A2", "B1", "B2", "C1"]
# decision 62: example words of the prompts (besides the ones read from languages/<lang>.yaml)
EXTRA_EXCLUDED = {
    "de": {"Mantel", "Tante", "Lehrer", "Klassenzimmer", "fahren", "Bank"},
    "es": {"abrigo", "tía", "enseñar", "panadería", "cocinar", "banco"},
    "fr": {"manteau", "tante", "enseigner", "boulangerie", "cuisiner", "glace"},
    "tr": {"palto", "teyze", "öğretmen", "yazar", "gözlük", "yıkamak", "düzleştirmek", "kayış", "yüz"},
}


def excluded(lang: str) -> set[str]:
    d = yaml.safe_load((ROOT / "languages" / f"{lang}.yaml").read_text(encoding="utf-8"))
    p = d.get("prompt") or {}
    out = set(EXTRA_EXCLUDED.get(lang, ()))
    out.add(p["senses_example"]["word"])
    out.add(p["content_example"]["word"])
    out |= set(re.findall(r'"([^"]+)"', p.get("word_family_examples", "")))
    for text in (p.get("cefr_guide") or {}).values():
        m = re.search(r"\(([^)]*)\)", text)
        if m:
            out |= {x.strip().split(" as ")[0] for x in m.group(1).split(",")}
    return {w.lower() for w in out}


def rows(lang: str):
    with open(ROOT / "data" / "derived" / "candidates" / f"{lang}.tsv", encoding="utf-8") as f:
        lines = (line for line in f if not line.startswith("#"))
        return [r for r in csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE) if r["tier"] == "core"]


def pick(lang: str, per_level: int = 18, seed: int = 63) -> list[tuple[str, str, str]]:
    rng = random.Random(f"{seed}:{lang}")
    ex = excluded(lang)
    out = []
    for lv in LEVELS:
        g = [r for r in rows(lang) if r["anchor_cefr"] == lv and r["lemma"].lower() not in ex]
        multi = [r for r in g if " " in r["lemma"]]
        single = [r for r in g if " " not in r["lemma"]]
        bridge = [r for r in single if "bridge" in r["sources"]]
        freq = [r for r in single if "bridge" not in r["sources"]]
        poly = sorted(bridge, key=lambda r: -len([x for x in r["en_senses"].split("|") if x.strip()]))[:60]
        chosen: dict[str, tuple[str, str, str]] = {}

        def take(pool, n, why):
            pool = [r for r in pool if r["lemma"] not in chosen]
            for r in rng.sample(pool, min(n, len(pool))):
                chosen[r["lemma"]] = (r["lemma"], lv, why)

        take(poly, 7, "polysemous")
        n_multi = 2 if multi else 0
        take(multi, n_multi, "multiword")
        take(freq, 3, "frequency_only")
        take(bridge, per_level - len(chosen), "bridge")
        take(single, per_level - len(chosen), "fill")
        out += sorted(chosen.values(), key=lambda x: x[0].lower())
    return out


def main() -> int:
    for lang in sys.argv[1:] or ["tr", "de", "es", "fr"]:
        words = pick(lang)
        path = ROOT / "data" / "pilot" / f"pilot_words_{lang}.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Pilot words for target '{lang}' (tools/make_pilot_lists.py, decision 63): {len(words)} words,\n"
                    f"# 18 per level A1–C1 (anchor level), polysemous / bridge / frequency-only / multiword mix.\n"
                    f"# Prompt example words (decision 62) excluded. One lemma per line; the comment is level + reason.\n")
            for w, lv, why in words:
                f.write(f"{w}  # {lv} {why}\n")
        print(f"{lang}: {len(words)} kelime → {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
