"""Commercial-licence candidate lists (decision 61): data/derived/candidates/<lang>.tsv
written by tools/build_candidates.py (concept bridge + licensed frequency + lexicon checks).

Only `tier = core` rows are read; the level is the anchor level (the sense vote decides the final one).
POS comes from the lexicons (Wikidata / Zemberek) and may be empty → "unknown"."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from wabeely.sources.base import RawEntry

# lexicon POS → shared POS set (wabeely.lang.COMMON_POS); None = drop that reading
POS_MAP = {
    "noun": "noun", "verb": "verb", "adjective": "adjective", "adverb": "adverb", "pronoun": "pronoun",
    "preposition": "preposition", "postposition": "preposition", "determiner": "determiner", "article": "determiner",
    "conjunction": "conjunction", "numeral": "numeral", "interjection": "interjection", "particle": "particle",
    "noun_phrase": "noun",
}


class CandidatesAdapter:
    def read(self, path: Path, source_name: str) -> Iterator[RawEntry]:
        with open(path, encoding="utf-8", newline="") as f:
            rows = (line for line in f if not line.startswith("#"))
            for row in csv.DictReader(rows, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row.get("tier") != "core":
                    continue
                poses: list[str] = []
                for p in (row.get("pos") or "").split(","):
                    m = POS_MAP.get(p.strip())
                    if m and m not in poses:
                        poses.append(m)
                extra = []
                if row.get("gender") and "," not in row["gender"]:   # ambiguous genders are not hints
                    extra.append(("gender", row["gender"]))
                if row.get("freq_rank"):
                    extra.append(("freq_rank", int(row["freq_rank"])))
                for pos in poses or ["unknown"]:
                    yield RawEntry(source=source_name, headword=row["lemma"].strip(), pos=pos,
                                   cefr=row.get("anchor_cefr") or None, extra=tuple(extra))
