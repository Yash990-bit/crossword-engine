from __future__ import annotations

import os
import tempfile
from datetime import date
from pathlib import Path

from schemas.news import CollectionReport, NewsDayBundle


class NewsStorage:
    def __init__(self, base_dir: str | Path = "data/news") -> None:
        self.base_dir = Path(base_dir)
        self.reports_dir = self.base_dir / "collection_reports"

    def bundle_path(self, news_date: date) -> Path:
        return self.base_dir / f"{news_date.isoformat()}.json"

    def report_path(self, news_date: date) -> Path:
        return self.reports_dir / f"{news_date.isoformat()}.json"

    def save(
        self,
        bundle: NewsDayBundle,
        report: CollectionReport,
        overwrite: bool = False,
    ) -> tuple[Path, Path]:
        b_path = self.bundle_path(bundle.news_date)
        r_path = self.report_path(report.news_date)

        if not overwrite and b_path.exists():
            raise FileExistsError(f"News bundle already exists: {b_path} (pass overwrite=True to replace)")

        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

        self._atomic_write(b_path, bundle.model_dump_json(indent=2))
        self._atomic_write(r_path, report.model_dump_json(indent=2))
        return b_path, r_path

    def load_bundle(self, news_date: date) -> NewsDayBundle:
        b_path = self.bundle_path(news_date)
        return NewsDayBundle.model_validate_json(b_path.read_text(encoding="utf-8"))

    def load_report(self, news_date: date) -> CollectionReport:
        r_path = self.report_path(news_date)
        return CollectionReport.model_validate_json(r_path.read_text(encoding="utf-8"))

    @staticmethod
    def _atomic_write(target: Path, content: str) -> None:
        fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(content)
            os.replace(tmp_name, target)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise
