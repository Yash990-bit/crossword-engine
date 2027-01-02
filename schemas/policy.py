from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PolicyMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default="1.0.0", min_length=1)
    revision: int = Field(default=0, ge=0)
    last_updated_round: int = Field(default=0, ge=0, le=100)


class TopicWeights(BaseModel):
    """Independent preference multipliers in [0.0, 1.0] per topic (at least one > 0)."""

    model_config = ConfigDict(extra="forbid")

    sports: float = Field(default=0.25, ge=0.0, le=1.0)
    entertainment: float = Field(default=0.25, ge=0.0, le=1.0)
    current_affairs: float = Field(default=0.25, ge=0.0, le=1.0)
    other: float = Field(default=0.25, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_nonzero_weights(self) -> TopicWeights:
        if self.sports + self.entertainment + self.current_affairs + self.other <= 0.0:
            raise ValueError("at least one topic weight must be greater than 0.0")
        return self


class DifficultyParameters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # 0.0 = obscure/niche words, 1.0 = highly recognizable everyday words
    word_familiarity: float = Field(default=0.5, ge=0.0, le=1.0)
    # 0.0 = indirect/cryptic clues, 1.0 = direct factual clues
    clue_directness: float = Field(default=0.5, ge=0.0, le=1.0)
    # 0.0 = minimal context/hints, 1.0 = rich contextual specificity
    clue_specificity: float = Field(default=0.5, ge=0.0, le=1.0)


class CreatorPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metadata: PolicyMetadata = Field(default_factory=PolicyMetadata)
    topic_weights: TopicWeights = Field(default_factory=TopicWeights)
    difficulty: DifficultyParameters = Field(default_factory=DifficultyParameters)
    lessons: list[str] = Field(default_factory=list)
