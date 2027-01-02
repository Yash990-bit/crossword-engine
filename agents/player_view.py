from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict

from schemas.grid_solution import GridSolution, GridWord
from schemas.puzzle import DirectionType


class PlayerWordView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    direction: DirectionType
    row: int
    col: int
    length: int
    clue: str
    pattern: str = ""


class PlayerPuzzleView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    puzzle_id: str
    news_date: date
    grid: list[str]
    words: list[PlayerWordView]


def build_player_view(solution: GridSolution) -> PlayerPuzzleView:
    """Construct an allowlisted player view with all answer letters masked as '_'."""
    masked_grid = [
        "".join("#" if ch == "#" else "_" for ch in row)
        for row in solution.grid
    ]
    words = [
        PlayerWordView(
            id=w.id,
            direction=w.direction,
            row=w.row,
            col=w.col,
            length=len(w.answer),
            clue=w.clue,
            pattern="_" * len(w.answer),
        )
        for w in solution.words
    ]
    return PlayerPuzzleView(
        puzzle_id=solution.puzzle_id,
        news_date=solution.news_date,
        grid=masked_grid,
        words=words,
    )


def word_pattern_from_grid(grid: list[str], word: GridWord) -> str:
    """Return the visible pattern (e.g. '_A__E_') for a word from the player's private grid."""
    dr, dc = (0, 1) if word.direction == "across" else (1, 0)
    r0, c0 = word.row - 1, word.col - 1
    return "".join(grid[r0 + dr * i][c0 + dc * i] for i in range(len(word.answer)))


def reveal_word_in_grid(grid: list[str], word: GridWord) -> list[str]:
    """Reveal a correctly solved word's letters in the player's private grid."""
    rows = [list(r) for r in grid]
    dr, dc = (0, 1) if word.direction == "across" else (1, 0)
    r0, c0 = word.row - 1, word.col - 1
    for i, ch in enumerate(word.answer):
        rows[r0 + dr * i][c0 + dc * i] = ch
    return ["".join(r) for r in rows]
