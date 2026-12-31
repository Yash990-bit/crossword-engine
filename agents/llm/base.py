from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from schemas.candidates import EvidenceScope
from schemas.puzzle import TopicType


class LLMError(Exception):
    """Base error for LLM provider failures."""


class LLMAuthError(LLMError):
    """Raised when LLM API credentials are missing or rejected."""


class LLMRateLimitError(LLMError):
    """Raised on HTTP 429 rate limiting."""


@dataclass
class LLMConfig:
    provider: str = "gemini"
    model: str = "gemini-2.5-flash"
    api_key_env_var: str = "GEMINI_API_KEY"
    timeout_seconds: float = 90.0
    max_retries: int = 2
    max_article_chars: int = 4000
    candidate_limit: int = 24
    min_viable_candidates: int = 8

    @property
    def api_key(self) -> str | None:
        return os.environ.get(self.api_key_env_var)


class LLMResponseItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    article_id: str = Field(min_length=1)
    answer: str = Field(min_length=1)
    original_form: str = Field(min_length=1)
    clue: str = Field(min_length=1)
    topic: TopicType
    evidence_quote: str = Field(min_length=1)
    evidence_scope: EvidenceScope
    explanation: str = Field(min_length=1)


class LLMExtractionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    candidates: list[LLMResponseItem] = Field(default_factory=list)


class LLMProvider(ABC):
    name: str

    @abstractmethod
    def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
        """Return raw JSON string matching LLMExtractionResponse."""
