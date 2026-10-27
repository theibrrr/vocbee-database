"""In-memory puzzle model (mirrors content.db puzzles / puzzle_words / puzzle_bonus_words)."""

from __future__ import annotations

from dataclasses import dataclass, field

ACROSS = "across"
DOWN = "down"
DIRECTIONS = (ACROSS, DOWN)

ROLE_TARGET = "target"
ROLE_LOWER = "lower"
ROLE_UPPER = "upper"
ROLES = (ROLE_TARGET, ROLE_LOWER, ROLE_UPPER)


@dataclass(frozen=True)
class PuzzleWord:
    answer: str
    row: int                 # 0-indexed
    col: int                 # 0-indexed
    direction: str           # 'across' | 'down'
    sense_id: int | None = None
    level_role: str = ROLE_TARGET
    cefr: str | None = None  # optional; validator prefers the sense's CEFR

    def cells(self) -> list[tuple[int, int, str]]:
        dr, dc = (0, 1) if self.direction == ACROSS else (1, 0)
        return [(self.row + i * dr, self.col + i * dc, ch) for i, ch in enumerate(self.answer)]


@dataclass(frozen=True)
class BonusWord:
    word: str
    lexeme_id: int | None = None


@dataclass
class Puzzle:
    target_lang: str
    cefr: str
    wheel: str
    rows: int
    cols: int
    words: list[PuzzleWord] = field(default_factory=list)
    bonus_words: list[BonusWord] = field(default_factory=list)
    puzzle_id: int | None = None
    quality: float | None = None

    def render(self, empty: str = ".") -> list[str]:
        """Grid as text rows, e.g. ['PLATE.', 'E..E..', ...]. Conflicts show as '?'."""
        grid = [[empty] * self.cols for _ in range(self.rows)]
        for w in self.words:
            for r, c, ch in w.cells():
                if 0 <= r < self.rows and 0 <= c < self.cols:
                    cur = grid[r][c]
                    grid[r][c] = ch if cur in (empty, ch) else "?"
        return ["".join(row) for row in grid]
