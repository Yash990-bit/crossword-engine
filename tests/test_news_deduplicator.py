from datetime import date, datetime, timezone

from news.deduplicator import canonicalize_url, deduplicate_articles
from schemas.news import NewsArticle


def _art(aid: str, url: str, title: str, source: str = "The Guardian") -> NewsArticle:
    return NewsArticle(
        article_id=aid,
        title=title,
        headline=title,
        url=url,
        canonical_url=canonicalize_url(url),
        source_name=source,
        published_date=date(2026, 12, 30),
        published_at_raw="2026-12-30T10:00:00Z",
        topic="sports",
        full_text="Body text.",
        full_text_status="extracted",
        retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        classification_method="provider_section:sport",
    )


def test_deduplicate_tracking_params_and_fragments() -> None:
    a1 = _art("1", "https://example.com/news/match?utm_source=x#top", "Match Report")
    a2 = _art("2", "https://example.com/news/match", "Match Report Different")
    res = deduplicate_articles([a1, a2])
    assert len(res.unique_articles) == 1
    assert res.duplicates_removed == 1


def test_deduplicate_same_title_same_source() -> None:
    a1 = _art("1", "https://example.com/a", "Big Merger Announced", source="Reuters")
    a2 = _art("2", "https://example.com/b", "Big Merger Announced!", source="Reuters")
    res = deduplicate_articles([a1, a2])
    assert len(res.unique_articles) == 1
    assert res.duplicates_removed == 1


def test_keep_same_story_different_publishers() -> None:
    a1 = _art("1", "https://a.com/story", "Big Merger Announced", source="Reuters")
    a2 = _art("2", "https://b.com/story", "Big Merger Announced", source="BBC")
    res = deduplicate_articles([a1, a2])
    assert len(res.unique_articles) == 2
    assert res.duplicates_removed == 0
