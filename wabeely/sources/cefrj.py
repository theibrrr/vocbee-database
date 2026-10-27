"""CEFR-J Vocabulary Profile 1.5 (CSV: headword,pos,CEFR,...)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterator

from wabeely.sources.base import RawEntry


class CefrjAdapter:
    def read(self, path: Path, source_name: str) -> Iterator[RawEntry]:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                yield RawEntry(
                    source=source_name,
                    headword=(row.get("headword") or "").strip(),
                    pos=(row.get("pos") or "").strip(),
                    cefr=(row.get("CEFR") or "").strip() or None,
                )
