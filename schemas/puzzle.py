from __future__ import annotations

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

GRID_SIZE = 9
WORD_COUNT = 8
PERSONA_MISS_LIMITS: dict[str, int] = {
    "sports_fan": 3,
    "entertainment_fan": 4,
    "current_affairs_fan": 6,
}

TopicType = Literal["sports", "entertainment", "current_affairs", "other"]
DirectionType = Literal["across", "down"]
PersonaType = Literal["sports_fan", "entertainment_fan", "current_affairs_fan"]


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    url: str
    published_date: date

    @field_validator("url")
    @classmethod
    def validate_url_prefix(cls, v: str) -> str:
        if not v.startswith("http"):
            raise ValueError("source url must start with 'http'")
        return v


class Word(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=2)
    direction: DirectionType
    row: int = Field(ge=1, le=GRID_SIZE)
    col: int = Field(ge=1, le=GRID_SIZE)
    answer: str = Field(min_length=3, max_length=GRID_SIZE)
    clue: str = Field(min_length=1)
    topic: TopicType
    source: Source

    @field_validator("answer")
    @classmethod
    def validate_answer_chars(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Z]+", v):
            raise ValueError("answer must contain only uppercase A-Z letters")
        return v

    @model_validator(mode="after")
    def validate_no_clue_leakage(self) -> Word:
        normalized_clue = re.sub(r"[^a-z]", "", self.clue.lower())
        if self.answer.lower() in normalized_clue:
            raise ValueError(f"{self.id}: clue contains the answer")
        return self


class Attempt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    word: str = Field(min_length=1)
    guess: str


class PersonaPlay(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona: PersonaType
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int = Field(ge=0, le=WORD_COUNT)


class Puzzle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    puzzle_id: str = Field(min_length=1)
    news_date: date
    grid: list[str]
    words: list[Word]
    plays: list[PersonaPlay]

    @field_validator("grid")
    @classmethod
    def validate_grid_shape_and_chars(cls, g: list[str]) -> list[str]:
        if len(g) != GRID_SIZE or any(
            len(r) != GRID_SIZE or not re.fullmatch(r"[A-Z#]+", r) for r in g
        ):
            raise ValueError("grid must be 9 strings of 9 characters, A-Z or #")
        return g

    @model_validator(mode="after")
    def validate_puzzle_consistency(self) -> Puzzle:
        # 1. Word count, unique IDs, unique answers, and source date matching
        if len(self.words) != WORD_COUNT:
            raise ValueError(f"need exactly {WORD_COUNT} words")
        words_by_id = {w.id: w for w in self.words}
        if len(words_by_id) != WORD_COUNT:
            raise ValueError("word IDs must be unique")
        if len({w.answer for w in self.words}) != WORD_COUNT:
            raise ValueError("duplicate answer")
        for w in self.words:
            if w.source.published_date != self.news_date:
                raise ValueError(f"{w.id}: source published_date is not news_date")

        # 2. Grid-to-words extraction & reading-order numbering (mirrors check_puzzle.py)
        def at(r: int, c: int) -> str:
            return self.grid[r][c] if 0 <= r < GRID_SIZE and 0 <= c < GRID_SIZE else "#"

        runs: dict[str, tuple[str, int, int, str]] = {}
        n = 0
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                if at(r, c) == "#":
                    continue
                starts = []
                for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                    if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                        w_str, y, x = "", r, c
                        while at(y, x) != "#":
                            w_str += at(y, x)
                            y += dr
                            x += dc
                        starts.append((d, w_str))
                if starts:
                    n += 1
                    for d, w_str in starts:
                        runs[f"{n}{d[0].upper()}"] = (d, r + 1, c + 1, w_str)

        listed = {k: (w.direction, w.row, w.col, w.answer) for k, w in words_by_id.items()}
        for k in runs.keys() | listed.keys():
            if runs.get(k) != listed.get(k):
                raise ValueError(f"{k}: grid has {runs.get(k)}, words has {listed.get(k)}")

        # 3. Connectivity of all non-# cells
        cells = {(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE) if self.grid[r][c] != "#"}
        seen: set[tuple[int, int]] = set()
        todo = list(cells)[:1]
        while todo:
            r, c = todo.pop()
            if (r, c) in seen or (r, c) not in cells:
                continue
            seen.add((r, c))
            todo.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
        if seen != cells:
            raise ValueError("words are not all connected")

        # 4. Plays validation (exact 3 personas, miss streaks, give-up, words_solved)
        personas = [p.persona for p in self.plays]
        if sorted(personas) != sorted(PERSONA_MISS_LIMITS):
            raise ValueError("need exactly one play per persona")

        for play in self.plays:
            limit = PERSONA_MISS_LIMITS[play.persona]
            streak = 0
            solved: set[str] = set()
            for attempt in play.attempts:
                if attempt.word not in words_by_id:
                    raise ValueError(f"{play.persona}: unknown word {attempt.word}")
                if streak >= limit:
                    raise ValueError(f"{play.persona}: kept playing after giving up")
                if attempt.guess == words_by_id[attempt.word].answer:
                    solved.add(attempt.word)
                    streak = 0
                else:
                    streak += 1
            if play.gave_up != (streak >= limit):
                raise ValueError(f"{play.persona}: gave_up does not match attempts")
            if play.words_solved != len(solved):
                raise ValueError(f"{play.persona}: words_solved should be {len(solved)}")

        return self
