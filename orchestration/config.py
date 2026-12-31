from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from orchestration.date_manager import validate_final_dates, validate_training_dates


class TrainingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=1)
    training_dates: list[date]
    news_provider: str = "guardian"
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    output_dir: Path = Path("data/training")
    policy_path: Path = Path("policies/creator_policy.json")
    improvement_log_path: Path = Path("logs/improvement_log.jsonl")
    run_state_path: Path = Path("data/training/run_state.json")
    max_grid_search_nodes: int = Field(default=50000, ge=1000)
    resume_enabled: bool = True
    production_mode: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> TrainingConfig:
        validate_training_dates(self.training_dates)
        return self

    def config_hash(self) -> str:
        payload = json.dumps(
            {
                "run_id": self.run_id,
                "training_dates": [d.isoformat() for d in self.training_dates],
                "news_provider": self.news_provider,
                "llm_provider": self.llm_provider,
                "llm_model": self.llm_model,
                "max_grid_search_nodes": self.max_grid_search_nodes,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class FinalEvalConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str = Field(min_length=1)
    submission_date: date
    final_dates: list[date]
    training_dates: list[date]
    news_provider: str = "guardian"
    llm_provider: str = "gemini"
    llm_model: str = "gemini-2.5-flash"
    output_dir: Path = Path("submission/puzzles")
    policy_path: Path = Path("policies/creator_policy.json")
    max_grid_search_nodes: int = Field(default=50000, ge=1000)
    production_mode: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> FinalEvalConfig:
        validate_training_dates(self.training_dates)
        validate_final_dates(self.final_dates, self.training_dates, self.submission_date)
        return self
