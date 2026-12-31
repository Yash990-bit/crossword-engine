from datetime import date

from news.date_verifier import verify_publication_date


def test_exact_matching_date_accepted() -> None:
    res = verify_publication_date("2026-12-30T14:20:00Z", date(2026, 12, 30))
    assert res.accepted is True
    assert res.published_date == date(2026, 12, 30)


def test_one_day_old_article_rejected() -> None:
    res = verify_publication_date("2026-12-29T23:59:59Z", date(2026, 12, 30))
    assert res.accepted is False
    assert "date_mismatch" in res.reason


def test_future_dated_article_rejected() -> None:
    res = verify_publication_date("2026-12-31", date(2026, 12, 30))
    assert res.accepted is False


def test_missing_date_rejected() -> None:
    res = verify_publication_date(None, date(2026, 12, 30))
    assert res.accepted is False
    assert res.reason == "missing_publication_date"


def test_invalid_date_rejected() -> None:
    res = verify_publication_date("not-a-date", date(2026, 12, 30))
    assert res.accepted is False
    assert res.reason == "invalid_publication_date"
