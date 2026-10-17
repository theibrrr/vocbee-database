"""CEFR level helpers."""

from __future__ import annotations

ALL_LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")


def normalize_level(value: str | None) -> str | None:
    if value is None:
        return None
    v = value.strip().upper()
    return v if v in ALL_LEVELS else None


def level_index(level: str) -> int:
    return ALL_LEVELS.index(level)


def lowest(*levels: str) -> str:
    return min(levels, key=level_index)


def level_diff(a: str, b: str) -> int:
    """Signed distance a - b (e.g. B1 vs A2 -> +1)."""
    return level_index(a) - level_index(b)
