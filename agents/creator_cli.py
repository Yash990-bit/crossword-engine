from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from agents.candidate_storage import CandidateStorage
from agents.creator import CreatorAgent
from agents.llm.base import LLMConfig, LLMError
from agents.llm.gemini import GeminiLLMProvider
from news.storage import NewsStorage
from schemas.policy import CreatorPolicy


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agents.creator_cli", description="Generate crossword candidates from news")
    parser.add_argument("--date", required=True, help="Target date in YYYY-MM-DD")
    parser.add_argument("--news-bundle", default=None, help="Optional explicit NewsDayBundle path")
    parser.add_argument("--output", default="data/candidates")
    parser.add_argument("--provider", default="gemini", choices=["gemini"])
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--candidate-limit", type=int, default=24)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None, llm_override=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        target_date = date.fromisoformat(args.date)
    except ValueError:
        print(f"ERROR: Invalid date '{args.date}'. Expected YYYY-MM-DD.", file=sys.stderr)
        return 2

    try:
        if args.news_bundle:
            from schemas.news import NewsDayBundle
            bundle = NewsDayBundle.model_validate_json(Path(args.news_bundle).read_text(encoding="utf-8"))
        else:
            bundle = NewsStorage().load_bundle(target_date)
    except Exception as exc:
        print(f"ERROR: Failed to load NewsDayBundle: {exc}", file=sys.stderr)
        return 1

    policy_path = Path("policies/creator_policy.json")
    policy = (
        CreatorPolicy.model_validate_json(policy_path.read_text(encoding="utf-8"))
        if policy_path.is_file()
        else CreatorPolicy()
    )

    config = LLMConfig(provider=args.provider, model=args.model, candidate_limit=args.candidate_limit)
    llm = llm_override or GeminiLLMProvider(config)
    agent = CreatorAgent(llm=llm, config=config)

    try:
        result = agent.generate_candidates(bundle, policy)
    except LLMError as exc:
        print(f"ERROR: LLM failure: {exc}", file=sys.stderr)
        return 1

    if result.status != "success" or result.pool is None:
        print(f"ERROR: Candidate generation {result.status}: {result.warnings}", file=sys.stderr)
        return 1

    if not args.dry_run:
        try:
            out_path = CandidateStorage(args.output).save(result.pool, overwrite=args.overwrite)
        except FileExistsError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        print(f"Saved candidate pool: {out_path}")

    print(
        f"Generated {result.pool.accepted_candidates} candidates for {target_date.isoformat()} "
        f"(rejected={result.pool.rejected_candidates}, topics={result.pool.topic_distribution})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
