from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

from news.config import NewsConfig
from news.providers.base import (
    NewsProvider,
    ProviderAuthError,
    ProviderError,
    ProviderRateLimitError,
    RawNewsItem,
)

# Balanced Guardian section buckets aligned with the 3 fixed personas
BALANCED_SECTIONS: tuple[str, ...] = (
    "sport|football",
    "film|music|culture|tv-and-radio",
    "politics|business|technology|world",
)


class GuardianProvider(NewsProvider):
    name = "guardian"

    def __init__(self, config: NewsConfig, opener=None) -> None:
        self.config = config
        self._opener = opener or urllib.request.urlopen

    def fetch_for_date(self, news_date: date, limit: int = 50) -> list[RawNewsItem]:
        api_key = self.config.api_key
        if not api_key:
            raise ProviderAuthError(
                f"Missing API key in environment variable {self.config.api_key_env_var}"
            )

        if limit >= 6:
            return self._fetch_balanced(news_date, limit, api_key)
        return self._fetch_query(news_date, limit, api_key, section=None)

    def _fetch_balanced(self, news_date: date, limit: int, api_key: str) -> list[RawNewsItem]:
        per_bucket = max(2, (limit + len(BALANCED_SECTIONS) - 1) // len(BALANCED_SECTIONS))
        seen_ids: set[str] = set()
        combined: list[RawNewsItem] = []

        for section in BALANCED_SECTIONS:
            bucket_items = self._fetch_query(news_date, per_bucket, api_key, section=section)
            for item in bucket_items:
                if item.article_id not in seen_ids:
                    seen_ids.add(item.article_id)
                    combined.append(item)
                    if len(combined) >= limit:
                        return combined

        if len(combined) < limit:
            extras = self._fetch_query(news_date, limit, api_key, section=None)
            for item in extras:
                if item.article_id not in seen_ids:
                    seen_ids.add(item.article_id)
                    combined.append(item)
                    if len(combined) >= limit:
                        break
        return combined

    def _fetch_query(
        self,
        news_date: date,
        limit: int,
        api_key: str,
        section: str | None,
    ) -> list[RawNewsItem]:
        items: list[RawNewsItem] = []
        date_str = news_date.isoformat()
        page = 1
        page_size = min(limit, self.config.page_size)

        while len(items) < limit and page <= self.config.max_pages:
            query: dict[str, str | int] = {
                "from-date": date_str,
                "to-date": date_str,
                "show-fields": "headline,bodyText",
                "page": page,
                "page-size": page_size,
                "api-key": api_key,
            }
            if section:
                query["section"] = section
            params = urllib.parse.urlencode(query)
            url = f"{self.config.api_base_url}?{params}"
            payload = self._get_json_with_retry(url)
            response = payload.get("response")
            if not isinstance(response, dict) or "results" not in response:
                raise ProviderError("Unexpected Guardian API response structure")

            results = response.get("results", [])
            if not results:
                break

            for r in results:
                fields = r.get("fields") or {}
                title = (r.get("webTitle") or "").strip()
                headline = (fields.get("headline") or title).strip()
                items.append(
                    RawNewsItem(
                        article_id=str(r.get("id") or r.get("webUrl") or ""),
                        title=title,
                        headline=headline,
                        url=str(r.get("webUrl") or ""),
                        source_name="The Guardian",
                        published_at_raw=r.get("webPublicationDate"),
                        provider=self.name,
                        section=r.get("sectionId"),
                        body_text=fields.get("bodyText"),
                    )
                )
                if len(items) >= limit:
                    break

            total_pages = int(response.get("pages", 1))
            if page >= total_pages:
                break
            page += 1

        return items

    def _get_json_with_retry(self, url: str) -> dict:
        req = urllib.request.Request(url, headers={"User-Agent": self.config.user_agent})
        last_err: Exception | None = None

        for attempt in range(self.config.max_retries + 1):
            try:
                with self._opener(req, timeout=self.config.timeout_seconds) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw)
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    raise ProviderAuthError(f"Guardian API auth failed: HTTP {exc.code}") from exc
                if exc.code == 404:
                    raise ProviderError("Guardian API endpoint not found: HTTP 404") from exc
                if exc.code == 429:
                    retry_after = exc.headers.get("Retry-After") if exc.headers else None
                    if attempt >= self.config.max_retries:
                        raise ProviderRateLimitError("Guardian API rate limit exceeded (HTTP 429)") from exc
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else (
                        self.config.backoff_base_seconds * (2**attempt)
                    )
                    time.sleep(delay)
                    last_err = exc
                    continue
                if exc.code >= 500 and attempt < self.config.max_retries:
                    time.sleep(self.config.backoff_base_seconds * (2**attempt))
                    last_err = exc
                    continue
                raise ProviderError(f"Guardian API HTTP error: {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    time.sleep(self.config.backoff_base_seconds * (2**attempt))
                    continue
                raise ProviderError(f"Guardian API request failed: {exc}") from exc

        raise ProviderError(f"Guardian API failed after retries: {last_err}")
