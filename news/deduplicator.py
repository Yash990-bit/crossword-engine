from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass, field

from schemas.news import NewsArticle

TRACKING_PARAMS = frozenset(
    {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "fbclid",
        "gclid",
        "ref",
    }
)


def canonicalize_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url.strip())
    query_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=False)
    filtered = [(k, v) for k, v in query_pairs if k.lower() not in TRACKING_PARAMS]
    clean_query = urllib.parse.urlencode(filtered)
    clean_path = parsed.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit(
        (parsed.scheme.lower(), parsed.netloc.lower(), clean_path, clean_query, "")
    )


def _normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", "", title.lower())).strip()


@dataclass
class DeduplicationResult:
    unique_articles: list[NewsArticle]
    duplicates_removed: int
    duplicate_reasons: list[str] = field(default_factory=list)


def deduplicate_articles(articles: list[NewsArticle]) -> DeduplicationResult:
    seen_urls: set[str] = set()
    seen_source_titles: set[tuple[str, str]] = set()
    unique: list[NewsArticle] = []
    reasons: list[str] = []

    for art in articles:
        c_url = canonicalize_url(art.url)
        if c_url in seen_urls:
            reasons.append(f"duplicate_canonical_url:{c_url}")
            continue

        norm_title = _normalize_title(art.title)
        title_key = (art.source_name.lower(), norm_title)
        if norm_title and title_key in seen_source_titles:
            reasons.append(f"duplicate_source_title:{art.source_name}:{norm_title}")
            continue

        seen_urls.add(c_url)
        if norm_title:
            seen_source_titles.add(title_key)
        unique.append(art)

    return DeduplicationResult(
        unique_articles=unique,
        duplicates_removed=len(articles) - len(unique),
        duplicate_reasons=reasons,
    )
