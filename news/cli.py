from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from news.collector import NewsCollector
from news.config import NewsConfig
from news.providers.base import ProviderError
from news.providers.guardian import GuardianProvider
from news.storage import NewsStorage


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="news.cli", description="Collect date-verified news")
    sub = parser.add_subparsers(dest="command", required=True)

    collect_p = sub.add_parser("collect", help="Collect news for a specific date")
    collect_p.add_argument("--date", required=True, help="Target date in YYYY-MM-DD format")
    collect_p.add_argument("--provider", default="guardian", choices=["guardian"])
    collect_p.add_argument("--limit", type=int, default=50)
    collect_p.add_argument("--output", default="data/news")
    collect_p.add_argument("--overwrite", action="store_true")
    collect_p.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None, provider_override=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        target_date = date.fromisoformat(args.date)
    except ValueError:
        print(f"ERROR: Invalid date '{args.date}'. Expected YYYY-MM-DD.", file=sys.stderr)
        return 2

    config = NewsConfig(provider=args.provider, output_dir=Path(args.output))
    provider = provider_override or GuardianProvider(config)
    collector = NewsCollector(provider=provider, config=config)

    try:
        bundle, report = collector.collect(target_date, limit=args.limit)
    except ProviderError as exc:
        print(f"ERROR: Provider failure: {exc}", file=sys.stderr)
        return 1

    if report.articles_accepted == 0:
        print(
            f"ERROR: 0 accepted articles for {target_date.isoformat()} "
            f"(discovered={report.articles_discovered}, rejected={report.articles_rejected})",
            file=sys.stderr,
        )
        return 1

    if not args.dry_run:
        storage = NewsStorage(base_dir=config.output_dir)
        try:
            b_path, r_path = storage.save(bundle, report, overwrite=args.overwrite)
        except FileExistsError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(f"Saved bundle: {b_path}")
        print(f"Saved report: {r_path}")

    print(
        f"Collected {report.articles_accepted} articles for {target_date.isoformat()} "
        f"(topics={report.topic_distribution}, extracted={report.full_text_extracted})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
