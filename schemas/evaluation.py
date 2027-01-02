from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.puzzle import PersonaType, TopicType

DifficultyStatus = Literal["too_hard", "on_target", "too_easy"]
WordSignal = Literal["solved_by_all", "missed_by_one", "missed_by_two", "missed_by_all"]
OverallStatus = Literal["all_on_target", "too_hard", "too_easy", "mixed"]


class PersonaEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona_id: PersonaType
    words_solved: int = Field(ge=0, le=8)
    total_words: int = Field(default=8, ge=1)
    solve_rate: float = Field(ge=0.0, le=1.0)
    target_min: int = 5
    target_max: int = 6
    difficulty_status: DifficultyStatus
    gave_up: bool
    total_attempts: int = Field(ge=0)
    correct_attempts: int = Field(ge=0)
    incorrect_attempts: int = Field(ge=0)
    final_consecutive_misses: int = Field(ge=0)


class WordDiagnostic(BaseModel):
    model_config = ConfigDict(extra="forbid")

    word_id: str = Field(min_length=2)
    topic: TopicType
    answer_length: int = Field(ge=3, le=9)
    solved_count: int = Field(ge=0, le=3)
    solved_by: list[PersonaType]
    missed_by: list[PersonaType]
    clue: str = Field(min_length=1)
    source_url: str
    difficulty_signal: WordSignal


class PuzzleEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evaluation_id: str = Field(min_length=1)
    puzzle_id: str = Field(min_length=1)
    news_date: date
    total_words: int = 8
    persona_evaluations: list[PersonaEvaluation]
    word_diagnostics: list[WordDiagnostic]
    on_target_count: int = Field(ge=0, le=3)
    too_hard_count: int = Field(ge=0, le=3)
    too_easy_count: int = Field(ge=0, le=3)
    overall_status: OverallStatus
    evaluated_at: datetime
    warnings: list[str] = Field(default_factory=list)


class PolicyAdjustment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str
    old_value: float
    new_value: float
    reason: str


class LearningFeedback(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evaluation_id: str
    overall_status: OverallStatus
    persona_statuses: dict[PersonaType, DifficultyStatus]
    hard_words: list[str] = Field(default_factory=list)
    easy_words: list[str] = Field(default_factory=list)
    recommended_adjustments: list[PolicyAdjustment] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    evidence_strength: Literal["strong", "moderate", "weak"] = "moderate"
    update_justified: bool
    no_update_reason: str | None = None
    lessons_learned: list[str] = Field(default_factory=list)


class ImprovementLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evaluation_id: str
    puzzle_id: str
    news_date: date
    previous_revision: int = Field(ge=0)
    new_revision: int = Field(ge=0)
    persona_solved: dict[PersonaType, int]
    persona_statuses: dict[PersonaType, DifficultyStatus]
    overall_status: OverallStatus
    hard_words: list[str] = Field(default_factory=list)
    easy_words: list[str] = Field(default_factory=list)
    changed_fields: list[PolicyAdjustment] = Field(default_factory=list)
    update_applied: bool
    reason: str
    lessons_learned: list[str] = Field(default_factory=list)
