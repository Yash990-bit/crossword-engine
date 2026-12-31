from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone

from news.classifier import classify_article
from news.config import NewsConfig
from news.date_verifier import verify_publication_date
from news.deduplicator import canonicalize_url, deduplicate_articles
from news.extractor import fetch_and_extract
from news.providers.base import NewsProvider, RawNewsItem
from schemas.news import CollectionReport, FullTextStatus, NewsArticle, NewsDayBundle, RejectedArticle


class NewsCollector:
    def __init__(
        self,
        provider: NewsProvider,
        config: NewsConfig | None = None,
        allow_http_extraction: bool = False,
    ) -> None:
        self.provider = provider
        self.config = config or NewsConfig()
        self.allow_http_extraction = allow_http_extraction

    def collect(
        self,
        news_date: date,
        limit: int = 50,
    ) -> tuple[NewsDayBundle, CollectionReport]:
        started_at = datetime.now(timezone.utc)
        raw_items: list[RawNewsItem] = self.provider.fetch_for_date(news_date, limit=limit)

        accepted: list[NewsArticle] = []
        rejected: list[RejectedArticle] = []
        date_mismatches = 0
        ft_extracted = 0
        ft_failed = 0
        warnings: list[str] = []

        for item in raw_items:
            if not item.url.startswith("http") or not item.title.strip():
                rejected.append(
                    RejectedArticle(
                        article_id=item.article_id or None,
                        url=item.url or None,
                        title=item.title or None,
                        published_at_raw=item.published_at_raw,
                        reason="invalid_source_metadata",
                    )
                )
                continue

            date_res = verify_publication_date(item.published_at_raw, news_date)
            if not date_res.accepted or date_res.published_date is None:
                if date_res.reason.startswith("date_mismatch"):
                    date_mismatches += 1
                rejected.append(
                    RejectedArticle(
                        article_id=item.article_id,
                        url=item.url,
                        title=item.title,
                        published_at_raw=item.published_at_raw,
                        reason=date_res.reason,
                    )
                )
                continue

            full_text: str | None = None
            ft_status: FullTextStatus = "unavailable"
            if item.body_text and item.body_text.strip():
                full_text = item.body_text.strip()
                ft_status = "extracted"
                ft_extracted += 1
            elif self.allow_http_extraction:
                ext = fetch_and_extract(
                    item.url,
                    timeout=self.config.timeout_seconds,
                    user_agent=self.config.user_agent,
                )
                full_text = ext.full_text
                ft_status = ext.status
                if ft_status == "extracted":
                    ft_extracted += 1
                else:
                    ft_failed += 1
            else:
                ft_failed += 1

            cls_res = classify_article(
                title=item.title,
                body_text=full_text,
                provider_section=item.section,
            )

            accepted.append(
                NewsArticle(
                    article_id=item.article_id,
                    title=item.title.strip(),
                    headline=(item.headline or item.title).strip(),
                    url=item.url,
                    canonical_url=canonicalize_url(item.url),
                    source_name=item.source_name,
                    published_date=date_res.published_date,
                    published_at_raw=item.published_at_raw or news_date.isoformat(),
                    topic=cls_res.topic,
                    full_text=full_text,
                    full_text_status=ft_status,
                    retrieved_at=datetime.now(timezone.utc),
                    provider=item.provider,
                    classification_method=cls_res.method,
                )
            )

        dedup = deduplicate_articles(accepted)
        unique_articles = dedup.unique_articles
        topic_counts = dict(Counter(a.topic for a in unique_articles))

        if not unique_articles:
            warnings.append(f"No accepted articles for {news_date.isoformat()}")

        finished_at = datetime.now(timezone.utc)
        bundle = NewsDayBundle(
            news_date=news_date,
            collected_at=finished_at,
            provider=self.provider.name,
            articles=unique_articles,
            topic_counts=topic_counts,
        )
        report = CollectionReport(
            news_date=news_date,
            started_at=started_at,
            finished_at=finished_at,
            provider=self.provider.name,
            articles_discovered=len(raw_items),
            articles_accepted=len(unique_articles),
            articles_rejected=len(rejected),
            duplicates_removed=dedup.duplicates_removed,
            date_mismatches=date_mismatches,
            full_text_extracted=ft_extracted,
            full_text_failed=ft_failed,
            topic_distribution=topic_counts,
            warnings=warnings,
            errors=[],
            rejected_records=rejected,
        )
        return bundle, report
