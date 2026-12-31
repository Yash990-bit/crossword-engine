import io
import json
import urllib.error
from datetime import date

import pytest

from news.config import NewsConfig
from news.providers.base import ProviderAuthError, ProviderError, ProviderRateLimitError
from news.providers.guardian import GuardianProvider


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._data = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def test_guardian_provider_success_and_pagination(monkeypatch) -> None:
    monkeypatch.setenv("GUARDIAN_API_KEY", "dummy-key")
    pages = {
        1: {
            "response": {
                "pages": 2,
                "results": [
                    {
                        "id": "sport/1",
                        "webTitle": "Match 1",
                        "webUrl": "https://theguardian.com/sport/1",
                        "webPublicationDate": "2026-12-30T10:00:00Z",
                        "sectionId": "sport",
                        "fields": {"headline": "Match 1", "bodyText": "Cricket match details."},
                    }
                ],
            }
        },
        2: {
            "response": {
                "pages": 2,
                "results": [
                    {
                        "id": "film/2",
                        "webTitle": "Film 2",
                        "webUrl": "https://theguardian.com/film/2",
                        "webPublicationDate": "2026-12-30T11:00:00Z",
                        "sectionId": "film",
                        "fields": {"headline": "Film 2", "bodyText": "Movie review."},
                    }
                ],
            }
        },
    }

    def fake_open(req, timeout=15.0):
        page_num = 1 if "page=1" in req.full_url else 2
        return _FakeResponse(pages[page_num])

    provider = GuardianProvider(NewsConfig(page_size=1, max_pages=3), opener=fake_open)
    items = provider.fetch_for_date(date(2026, 12, 30), limit=5)
    assert len(items) == 2
    assert items[0].article_id == "sport/1"
    assert items[1].section == "film"


def test_guardian_provider_missing_key_raises_auth_error(monkeypatch) -> None:
    monkeypatch.delenv("GUARDIAN_API_KEY", raising=False)
    provider = GuardianProvider(NewsConfig())
    with pytest.raises(ProviderAuthError):
        provider.fetch_for_date(date(2026, 12, 30))


def test_guardian_provider_401_raises_auth_error(monkeypatch) -> None:
    monkeypatch.setenv("GUARDIAN_API_KEY", "bad-key")

    def fake_open(req, timeout=15.0):
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, io.BytesIO(b""))

    provider = GuardianProvider(NewsConfig(), opener=fake_open)
    with pytest.raises(ProviderAuthError):
        provider.fetch_for_date(date(2026, 12, 30))


def test_guardian_provider_429_raises_rate_limit(monkeypatch) -> None:
    monkeypatch.setenv("GUARDIAN_API_KEY", "key")

    def fake_open(req, timeout=15.0):
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO(b""))

    provider = GuardianProvider(NewsConfig(max_retries=0), opener=fake_open)
    with pytest.raises(ProviderRateLimitError):
        provider.fetch_for_date(date(2026, 12, 30))


def test_guardian_provider_timeout_raises_provider_error(monkeypatch) -> None:
    monkeypatch.setenv("GUARDIAN_API_KEY", "key")

    def fake_open(req, timeout=15.0):
        raise TimeoutError("timed out")

    provider = GuardianProvider(NewsConfig(max_retries=0), opener=fake_open)
    with pytest.raises(ProviderError):
        provider.fetch_for_date(date(2026, 12, 30))
