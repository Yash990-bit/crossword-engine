from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


class ProviderError(Exception):
    """Base error for news provider failures."""


class ProviderAuthError(ProviderError):
    """Raised on HTTP 401/403 or missing credentials."""


class ProviderRateLimitError(ProviderError):
    """Raised on HTTP 429 rate limiting."""


@dataclass
class RawNewsItem:
    article_id: str
    title: str
    headline: str
    url: str
    source_name: str
    published_at_raw: str | None
    provider: str
    section: str | None = None
    body_text: str | None = None


class NewsProvider(ABC):
    name: str

    @abstractmethod
    def fetch_for_date(self, news_date: date, limit: int = 50) -> list[RawNewsItem]:
        """Fetch raw news items for an exact calendar date."""
