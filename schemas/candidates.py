from __future__ import annotations

import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from schemas.puzzle import TopicType

EvidenceScope = Literal["headline", "full_text"]
GroundingStatus = Literal["grounded", "rejected"]


class CandidateSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    article_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: str
    published_date: date
    source_name: str = Field(min_length=1)

    @field_validator("url")
    @classmethod
    def validate_url_prefix(cls, v: str) -> str:
        if not v.startswith("http"):
            raise ValueError("source url must start with 'http'")
        return v


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_quote: str = Field(min_length=1)
    evidence_scope: EvidenceScope


class CrosswordCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidate_id: str = Field(min_length=1)
    answer: str = Field(min_length=3, max_length=9)
    original_form: str = Field(min_length=1)
    clue: str = Field(min_length=1)
    topic: TopicType
    source: CandidateSource
    evidence: Evidence
    word_length: int = Field(ge=3, le=9)
    word_familiarity: float = Field(default=0.5, ge=0.0, le=1.0)
    clue_directness: float = Field(default=0.5, ge=0.0, le=1.0)
    clue_specificity: float = Field(default=0.5, ge=0.0, le=1.0)
    grounding_status: GroundingStatus = "grounded"
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
    rejection_reasons: list[str] = Field(default_factory=list)

    @field_validator("answer")
    @classmethod
    def validate_answer_format(cls, v: str) -> str:
        if not re.fullmatch(r"[A-Z]+", v):
            raise ValueError("answer must contain only uppercase A-Z letters")
        return v

    @model_validator(mode="after")
    def validate_consistency(self) -> CrosswordCandidate:
        if self.word_length != len(self.answer):
            raise ValueError(f"word_length {self.word_length} != len(answer) {len(self.answer)}")
        normalized_clue = re.sub(r"[^a-z]", "", self.clue.lower())
        if self.answer.lower() in normalized_clue:
            raise ValueError(f"{self.candidate_id}: clue contains the answer")
        return self


class CandidatePool(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pool_id: str = Field(min_length=1)
    news_date: date
    created_at: datetime
    policy_revision: int = Field(ge=0)
    candidates: list[CrosswordCandidate]
    total_candidates: int = Field(ge=0)
    accepted_candidates: int = Field(ge=0)
    rejected_candidates: int = Field(ge=0)
    topic_distribution: dict[str, int] = Field(default_factory=dict)
    generation_metadata: dict[str, str | int | float] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_pool_consistency(self) -> CandidatePool:
        seen_ids: set[str] = set()
        seen_answers: set[str] = set()
        for c in self.candidates:
            if c.source.published_date != self.news_date:
                raise ValueError(
                    f"Candidate {c.candidate_id} source date {c.source.published_date} != {self.news_date}"
                )
            if c.candidate_id in seen_ids:
                raise ValueError(f"Duplicate candidate_id: {c.candidate_id}")
            seen_ids.add(c.candidate_id)
            if c.answer in seen_answers:
                raise ValueError(f"Duplicate answer in pool: {c.answer}")
            seen_answers.add(c.answer)

        if self.accepted_candidates != len(self.candidates):
            raise ValueError(
                f"accepted_candidates ({self.accepted_candidates}) != len(candidates) ({len(self.candidates)})"
            )
        if self.total_candidates != self.accepted_candidates + self.rejected_candidates:
            raise ValueError("total_candidates must equal accepted_candidates + rejected_candidates")
        return self
