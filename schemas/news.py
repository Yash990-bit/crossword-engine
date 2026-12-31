from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from schemas.puzzle import TopicType

FullTextStatus = Literal[
    "extracted",
    "unavailable",
    "paywalled",
    "blocked",
    "extraction_failed",
]


class NewsArticle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    article_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    headline: str = Field(min_length=1)
    url: str
    canonical_url: str = Field(min_length=1)
    source_name: str = Field(min_length=1)
    published_date: date
    published_at_raw: str = Field(min_length=1)
    topic: TopicType
    full_text: str | None = None
    full_text_status: FullTextStatus
    retrieved_at: datetime
    provider: str = Field(min_length=1)
    classification_method: str = Field(min_length=1)

    @field_validator("url", "canonical_url")
    @classmethod
    def validate_http_url(cls, v: str) -> str:
        if not v.startswith("http"):
            raise ValueError("URL must start with 'http'")
        return v

    @model_validator(mode="after")
    def validate_content_status_consistency(self) -> NewsArticle:
        if self.full_text_status == "extracted":
            if not self.full_text or not self.full_text.strip():
                raise ValueError("full_text must be non-empty when full_text_status is 'extracted'")
        else:
            if self.full_text is not None:
                raise ValueError("full_text must be None when full_text_status is not 'extracted'")
        return self


class RejectedArticle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    article_id: str | None = None
    url: str | None = None
    title: str | None = None
    published_at_raw: str | None = None
    reason: str = Field(min_length=1)


class NewsDayBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    news_date: date
    collected_at: datetime
    provider: str = Field(min_length=1)
    articles: list[NewsArticle]
    topic_counts: dict[str, int] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_bundle_consistency(self) -> NewsDayBundle:
        seen_ids: set[str] = set()
        seen_urls: set[str] = set()
        for art in self.articles:
            if art.published_date != self.news_date:
                raise ValueError(
                    f"Article {art.article_id} published_date {art.published_date} != {self.news_date}"
                )
            if art.article_id in seen_ids:
                raise ValueError(f"Duplicate article_id: {art.article_id}")
            seen_ids.add(art.article_id)
            if art.canonical_url in seen_urls:
                raise ValueError(f"Duplicate canonical_url: {art.canonical_url}")
            seen_urls.add(art.canonical_url)
        return self


class CollectionReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    news_date: date
    started_at: datetime
    finished_at: datetime
    provider: str = Field(min_length=1)
    articles_discovered: int = Field(ge=0)
    articles_accepted: int = Field(ge=0)
    articles_rejected: int = Field(ge=0)
    duplicates_removed: int = Field(ge=0)
    date_mismatches: int = Field(ge=0)
    full_text_extracted: int = Field(ge=0)
    full_text_failed: int = Field(ge=0)
    topic_distribution: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    rejected_records: list[RejectedArticle] = Field(default_factory=list)
