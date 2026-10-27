"""Source adapter interface. Each adapter turns one raw file into RawEntry rows;
all normalisation/filtering happens in wabeely.ingest so rules stay in one place."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Protocol


@dataclass(frozen=True)
class RawEntry:
    source: str
    headword: str
    pos: str
    cefr: str | None
    # optional source hints kept on the word (decision 63): {"gender": "f", "freq_rank": 812}
    extra: tuple[tuple[str, object], ...] = ()


class SourceAdapter(Protocol):
    def read(self, path: Path, source_name: str) -> Iterator[RawEntry]: ...


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def read_source_meta(path: Path) -> dict:
    """SOURCE.json next to the raw file (url, license, sha256, downloaded_at)."""
    meta_path = path.parent / "SOURCE.json"
    if meta_path.exists():
        return json.loads(meta_path.read_text(encoding="utf-8"))
    return {}
