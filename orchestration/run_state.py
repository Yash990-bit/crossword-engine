from __future__ import annotations

import os
import tempfile
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class RunState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    config_hash: str
    completed_rounds: list[int] = Field(default_factory=list)
    puzzle_paths: dict[int, str] = Field(default_factory=dict)
    policy_revisions: dict[int, int] = Field(default_factory=dict)


class RunStateStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> RunState | None:
        if not self.path.is_file():
            return None
        return RunState.model_validate_json(self.path.read_text(encoding="utf-8"))

    def save(self, state: RunState) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix=".tmp_state_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(state.model_dump_json(indent=2))
            os.replace(tmp_name, self.path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
