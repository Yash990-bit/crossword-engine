from __future__ import annotations

import re
from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from schemas.puzzle import DirectionType, GRID_SIZE, Source, TopicType, WORD_COUNT


class GridWord(BaseModel):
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


class SolverMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    algorithm: str = "deterministic_backtracking"
    nodes_explored: int = Field(ge=0)
    backtracks: int = Field(ge=0)
    pool_size: int = Field(ge=0)
    eligible_count: int = Field(ge=0)
    max_search_nodes: int = Field(ge=1)
    grid_score: float = Field(ge=0.0)
    status: str = "solved"


class GridSolution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    puzzle_id: str = Field(min_length=1)
    news_date: date
    grid: list[str]
    words: list[GridWord]
    selected_candidate_ids: list[str]
    solver_metadata: SolverMetadata
    validation_summary: dict[str, bool | int | str] = Field(default_factory=dict)

    @field_validator("grid")
    @classmethod
    def validate_grid_shape(cls, g: list[str]) -> list[str]:
        if len(g) != GRID_SIZE or any(
            len(r) != GRID_SIZE or not re.fullmatch(r"[A-Z#]+", r) for r in g
        ):
            raise ValueError("grid must be 9 strings of 9 characters, A-Z or #")
        return g

    @model_validator(mode="after")
    def validate_counts_and_dates(self) -> GridSolution:
        if len(self.words) != WORD_COUNT:
            raise ValueError(f"need exactly {WORD_COUNT} words")
        if len({w.id for w in self.words}) != WORD_COUNT:
            raise ValueError("word IDs must be unique")
        if len({w.answer for w in self.words}) != WORD_COUNT:
            raise ValueError("duplicate answer")
        if len(self.selected_candidate_ids) != WORD_COUNT:
            raise ValueError(f"need exactly {WORD_COUNT} selected_candidate_ids")
        for w in self.words:
            if w.source.published_date != self.news_date:
                raise ValueError(f"{w.id}: source published_date != news_date")
        return self
