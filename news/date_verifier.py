from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class DateVerificationResult:
    accepted: bool
    published_date: date | None
    reason: str


def parse_publication_date(published_at_raw: str | None) -> date | None:
    """Parse an explicit ISO-8601 timestamp or YYYY-MM-DD date without converting timezone."""
    if not published_at_raw or not published_at_raw.strip():
        return None
    raw = published_at_raw.strip()
    # Exact YYYY-MM-DD
    if len(raw) == 10:
        try:
            return date.fromisoformat(raw)
        except ValueError:
            return None
    # ISO-8601 datetime (e.g. 2026-12-30T14:20:00Z or 2026-12-30T14:20:00+05:30)
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(normalized)
        return dt.date()
    except ValueError:
        return None


def verify_publication_date(
    published_at_raw: str | None,
    requested_news_date: date,
) -> DateVerificationResult:
    if not published_at_raw or not published_at_raw.strip():
        return DateVerificationResult(
            accepted=False,
            published_date=None,
            reason="missing_publication_date",
        )

    parsed = parse_publication_date(published_at_raw)
    if parsed is None:
        return DateVerificationResult(
            accepted=False,
            published_date=None,
            reason="invalid_publication_date",
        )

    if parsed != requested_news_date:
        return DateVerificationResult(
            accepted=False,
            published_date=parsed,
            reason=f"date_mismatch:{parsed.isoformat()}!={requested_news_date.isoformat()}",
        )

    return DateVerificationResult(
        accepted=True,
        published_date=parsed,
        reason="exact_match",
    )
