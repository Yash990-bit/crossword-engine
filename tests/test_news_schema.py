from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

from schemas.news import CollectionReport, NewsArticle, NewsDayBundle


def _make_article(**overrides) -> dict:
    base = {
        "article_id": "art-1",
        "title": "Sprinter wins gold",
        "headline": "Sprinter wins gold",
        "url": "https://example.com/sports/sprinter",
        "canonical_url": "https://example.com/sports/sprinter",
        "source_name": "The Guardian",
        "published_date": date(2026, 12, 30),
        "published_at_raw": "2026-12-30T10:00:00Z",
        "topic": "sports",
        "full_text": "Full article text here.",
        "full_text_status": "extracted",
        "retrieved_at": datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        "provider": "guardian",
        "classification_method": "provider_section:sport",
    }
    base.update(overrides)
    return base


def test_valid_news_article() -> None:
    art = NewsArticle.model_validate(_make_article())
    assert art.article_id == "art-1"


def test_invalid_url_rejected() -> None:
    with pytest.raises(ValidationError):
        NewsArticle.model_validate(_make_article(url="ftp://example.com/1"))


def test_empty_title_rejected() -> None:
    with pytest.raises(ValidationError):
        NewsArticle.model_validate(_make_article(title=""))


def test_extracted_without_text_rejected() -> None:
    with pytest.raises(ValidationError):
        NewsArticle.model_validate(_make_article(full_text=None, full_text_status="extracted"))


def test_unavailable_with_text_rejected() -> None:
    with pytest.raises(ValidationError):
        NewsArticle.model_validate(_make_article(full_text="some text", full_text_status="unavailable"))


def test_unexpected_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        NewsArticle.model_validate(_make_article(extra_key="bad"))


def test_bundle_rejects_mismatched_date() -> None:
    art = NewsArticle.model_validate(_make_article(published_date=date(2026, 12, 29)))
    with pytest.raises(ValidationError):
        NewsDayBundle(
            news_date=date(2026, 12, 30),
            collected_at=datetime.now(timezone.utc),
            provider="guardian",
            articles=[art],
        )


def test_bundle_rejects_duplicate_ids() -> None:
    a1 = NewsArticle.model_validate(_make_article(article_id="dup", canonical_url="https://example.com/1"))
    a2 = NewsArticle.model_validate(_make_article(article_id="dup", canonical_url="https://example.com/2"))
    with pytest.raises(ValidationError):
        NewsDayBundle(
            news_date=date(2026, 12, 30),
            collected_at=datetime.now(timezone.utc),
            provider="guardian",
            articles=[a1, a2],
        )


def test_valid_collection_report() -> None:
    rep = CollectionReport(
        news_date=date(2026, 12, 30),
        started_at=datetime.now(timezone.utc),
        finished_at=datetime.now(timezone.utc),
        provider="guardian",
        articles_discovered=5,
        articles_accepted=3,
        articles_rejected=2,
        duplicates_removed=0,
        date_mismatches=1,
        full_text_extracted=2,
        full_text_failed=1,
    )
    assert rep.articles_accepted == 3
