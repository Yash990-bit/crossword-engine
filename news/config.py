from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class NewsConfig:
    provider: str = "guardian"
    api_base_url: str = "https://content.guardianapis.com/search"
    api_key_env_var: str = "GUARDIAN_API_KEY"
    timeout_seconds: float = 15.0
    max_retries: int = 3
    backoff_base_seconds: float = 1.0
    page_size: int = 50
    max_pages: int = 3
    user_agent: str = "crossword-engine/0.1.0"
    output_dir: Path = Path("data/news")

    @property
    def api_key(self) -> str | None:
        return os.environ.get(self.api_key_env_var)
