from __future__ import annotations

import os
import tempfile
from datetime import date
from pathlib import Path

from schemas.candidates import CandidatePool


class CandidateStorage:
    def __init__(self, base_dir: str | Path = "data/candidates") -> None:
        self.base_dir = Path(base_dir)

    def pool_path(self, news_date: date) -> Path:
        return self.base_dir / f"{news_date.isoformat()}.json"

    def save(self, pool: CandidatePool, overwrite: bool = False) -> Path:
        target = self.pool_path(pool.news_date)
        if not overwrite and target.exists():
            raise FileExistsError(f"Candidate pool already exists: {target} (pass overwrite=True)")
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._atomic_write(target, pool.model_dump_json(indent=2))
        return target

    def load(self, news_date: date) -> CandidatePool:
        target = self.pool_path(news_date)
        return CandidatePool.model_validate_json(target.read_text(encoding="utf-8"))

    @staticmethod
    def _atomic_write(target: Path, content: str) -> None:
        fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(content)
            os.replace(tmp_name, target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
