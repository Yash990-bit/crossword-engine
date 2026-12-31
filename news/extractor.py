from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser

from schemas.news import FullTextStatus


@dataclass
class ExtractionResult:
    headline: str | None
    full_text: str | None
    status: FullTextStatus
    published_at_raw: str | None = None
    source_name: str | None = None
    warning: str | None = None


class _ArticleHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.json_ld_blocks: list[str] = []
        self.paragraphs: list[str] = []
        self.title_text: str = ""
        self._in_title = False
        self._in_p = False
        self._in_json_ld = False
        self._skip_depth = 0
        self._current_buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        t = tag.lower()
        if t in ("nav", "footer", "aside", "script", "style", "noscript"):
            if t == "script" and attr_map.get("type", "").lower() == "application/ld+json":
                self._in_json_ld = True
                self._current_buf = []
                return
            self._skip_depth += 1
            return
        if t == "meta":
            key = (attr_map.get("property") or attr_map.get("name") or "").lower()
            val = attr_map.get("content", "").strip()
            if key and val:
                self.meta[key] = val
        elif t == "title":
            self._in_title = True
            self._current_buf = []
        elif t == "p" and self._skip_depth == 0:
            self._in_p = True
            self._current_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script" and self._in_json_ld:
            self._in_json_ld = False
            self.json_ld_blocks.append("".join(self._current_buf).strip())
            self._current_buf = []
            return
        if t in ("nav", "footer", "aside", "script", "style", "noscript"):
            if self._skip_depth > 0:
                self._skip_depth -= 1
            return
        if t == "title" and self._in_title:
            self._in_title = False
            self.title_text = "".join(self._current_buf).strip()
            self._current_buf = []
        elif t == "p" and self._in_p:
            self._in_p = False
            text = re.sub(r"\s+", " ", "".join(self._current_buf)).strip()
            if len(text) >= 20:
                self.paragraphs.append(text)
            self._current_buf = []

    def handle_data(self, data: str) -> None:
        if self._in_json_ld or self._in_title or self._in_p:
            self._current_buf.append(data)


PAYWALL_MARKERS = ("subscribe to continue reading", "this content is for subscribers", "paywall")


def extract_from_html(html: str) -> ExtractionResult:
    if not html or not html.strip():
        return ExtractionResult(headline=None, full_text=None, status="unavailable", warning="Empty HTML")

    parser = _ArticleHTMLParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as exc:
        return ExtractionResult(
            headline=None,
            full_text=None,
            status="extraction_failed",
            warning=f"HTML parse error: {exc}",
        )

    ld_published: str | None = None
    ld_headline: str | None = None
    ld_source: str | None = None
    for block in parser.json_ld_blocks:
        try:
            obj = json.loads(block)
            items = obj if isinstance(obj, list) else [obj]
            for item in items:
                if not isinstance(item, dict):
                    continue
                if not ld_published and isinstance(item.get("datePublished"), str):
                    ld_published = item["datePublished"].strip()
                if not ld_headline and isinstance(item.get("headline"), str):
                    ld_headline = item["headline"].strip()
                pub = item.get("publisher")
                if not ld_source and isinstance(pub, dict) and isinstance(pub.get("name"), str):
                    ld_source = pub["name"].strip()
        except json.JSONDecodeError:
            continue

    headline = (
        ld_headline
        or parser.meta.get("og:title")
        or parser.meta.get("twitter:title")
        or parser.title_text
        or None
    )
    published_at_raw = (
        ld_published
        or parser.meta.get("article:published_time")
        or parser.meta.get("pubdate")
        or None
    )
    source_name = ld_source or parser.meta.get("og:site_name") or None

    lower_html = html.lower()
    if any(marker in lower_html for marker in PAYWALL_MARKERS):
        return ExtractionResult(
            headline=headline,
            full_text=None,
            status="paywalled",
            published_at_raw=published_at_raw,
            source_name=source_name,
            warning="Paywall marker detected",
        )

    body = "\n\n".join(parser.paragraphs).strip()
    if not body:
        return ExtractionResult(
            headline=headline,
            full_text=None,
            status="unavailable",
            published_at_raw=published_at_raw,
            source_name=source_name,
            warning="No article body paragraphs extracted",
        )

    return ExtractionResult(
        headline=headline,
        full_text=body,
        status="extracted",
        published_at_raw=published_at_raw,
        source_name=source_name,
    )


def fetch_and_extract(url: str, timeout: float = 15.0, user_agent: str = "crossword-engine/0.1.0", opener=None) -> ExtractionResult:
    open_fn = opener or urllib.request.urlopen
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with open_fn(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return extract_from_html(raw)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return ExtractionResult(headline=None, full_text=None, status="blocked", warning=f"HTTP {exc.code}")
        if exc.code == 402:
            return ExtractionResult(headline=None, full_text=None, status="paywalled", warning="HTTP 402")
        return ExtractionResult(headline=None, full_text=None, status="extraction_failed", warning=f"HTTP {exc.code}")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return ExtractionResult(headline=None, full_text=None, status="extraction_failed", warning=str(exc))
