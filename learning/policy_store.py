from __future__ import annotations

import os
import tempfile
from pathlib import Path

from schemas.policy import CreatorPolicy


class PolicyStore:
    def __init__(self, path: str | Path = "policies/creator_policy.json") -> None:
        self.path = Path(path)

    def load(self) -> CreatorPolicy:
        if not self.path.is_file():
            return CreatorPolicy()
        return CreatorPolicy.model_validate_json(self.path.read_text(encoding="utf-8"))

    def save(self, policy: CreatorPolicy) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        content = policy.model_dump_json(indent=2)
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix=".tmp_policy_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(content)
            os.replace(tmp_name, self.path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
        return self.path
