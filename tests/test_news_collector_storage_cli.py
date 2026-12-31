from datetime import date
from pathlib import Path

import pytest

from news.cli import main as cli_main
from news.collector import NewsCollector
from news.providers.base import NewsProvider, RawNewsItem
from news.storage import NewsStorage


class _FakeProvider(NewsProvider):
    name = "fake"

    def __init__(self, items: list[RawNewsItem]) -> None:
        self._items = items

    def fetch_for_date(self, news_date: date, limit: int = 50) -> list[RawNewsItem]:
        return self._items[:limit]


def test_collector_mixed_valid_and_rejected() -> None:
    items = [
        RawNewsItem("1", "Wicket seals win", "Wicket seals win", "https://ex.com/1", "Guardian", "2026-12-30T10:00:00Z", "fake", "sport", "Full text."),
        RawNewsItem("2", "Old story", "Old story", "https://ex.com/2", "Guardian", "2026-12-29T10:00:00Z", "fake", "sport", "Old text."),
        RawNewsItem("3", "Missing date", "Missing date", "https://ex.com/3", "Guardian", None, "fake", "film", "Text."),
    ]
    collector = NewsCollector(provider=_FakeProvider(items))
    bundle, report = collector.collect(date(2026, 12, 30))
    assert report.articles_discovered == 3
    assert report.articles_accepted == 1
    assert report.articles_rejected == 2
    assert report.date_mismatches == 1
    assert len(bundle.articles) == 1


def test_storage_save_load_and_overwrite_protection(tmp_path: Path) -> None:
    items = [
        RawNewsItem("1", "Wicket seals win", "Wicket seals win", "https://ex.com/1", "Guardian", "2026-12-30T10:00:00Z", "fake", "sport", "Full text."),
    ]
    bundle, report = NewsCollector(provider=_FakeProvider(items)).collect(date(2026, 12, 30))
    storage = NewsStorage(base_dir=tmp_path)
    storage.save(bundle, report)

    loaded_bundle = storage.load_bundle(date(2026, 12, 30))
    loaded_report = storage.load_report(date(2026, 12, 30))
    assert loaded_bundle.articles[0].article_id == "1"
    assert loaded_report.articles_accepted == 1

    with pytest.raises(FileExistsError):
        storage.save(bundle, report, overwrite=False)

    storage.save(bundle, report, overwrite=True)


def test_cli_collect_success_and_invalid_date(tmp_path: Path) -> None:
    items = [
        RawNewsItem("1", "Wicket seals win", "Wicket seals win", "https://ex.com/1", "Guardian", "2026-12-30T10:00:00Z", "fake", "sport", "Full text."),
    ]
    rc = cli_main(["collect", "--date", "2026-12-30", "--output", str(tmp_path)], provider_override=_FakeProvider(items))
    assert rc == 0
    assert (tmp_path / "2026-12-30.json").is_file()
    assert (tmp_path / "collection_reports" / "2026-12-30.json").is_file()

    bad_rc = cli_main(["collect", "--date", "30-12-2026"])
    assert bad_rc == 2
