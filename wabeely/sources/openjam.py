"""Openjam data/json/words_en.json.

Each word has a single `level` and a list of senses with `part_of_speech`;
we emit one RawEntry per distinct POS. Disabled in config until the user
decides (its CEFR levels are frequency-rank buckets derived from wordfreq)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterator

from wabeely.sources.base import RawEntry


class OpenjamAdapter:
    def read(self, path: Path, source_name: str) -> Iterator[RawEntry]:
        words = json.loads(Path(path).read_text(encoding="utf-8"))
        for w in words:
            headword = (w.get("english") or "").strip()
            level = w.get("level")
            seen: list[str] = []
            for s in w.get("senses") or []:
                pos = (s.get("part_of_speech") or "").strip()
                if pos and pos not in seen:
                    seen.append(pos)
            for pos in seen or [""]:
                yield RawEntry(source=source_name, headword=headword, pos=pos, cefr=level)
