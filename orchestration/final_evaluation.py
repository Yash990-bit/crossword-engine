from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agents.llm.base import LLMConfig, LLMProvider
from agents.llm.gemini import GeminiLLMProvider
from learning.policy_store import PolicyStore
from news.config import NewsConfig
from news.providers.base import NewsProvider
from news.providers.guardian import GuardianProvider
from orchestration.config import FinalEvalConfig
from orchestration.preflight import run_preflight
from orchestration.round_runner import execute_puzzle_pipeline
from schemas.puzzle import Puzzle


def run_final_evaluation(
    config: FinalEvalConfig,
    news_provider: NewsProvider,
    creator_llm: LLMProvider,
    player_llm: LLMProvider,
) -> list[Puzzle]:
    pre = run_preflight(production_mode=config.production_mode)
    if not pre.passed:
        raise RuntimeError(
            f"Preflight failed (blocked={pre.blocked}, missing_env={pre.missing_env_vars}, errors={pre.errors})"
        )

    # Freeze the trained CreatorPolicy for all 3 final unseen puzzles
    frozen_policy = PolicyStore(config.policy_path).load()
    puzzles: list[Puzzle] = []

    for idx, news_date in enumerate(config.final_dates, start=1):
        puzzle_id = f"final-{idx}"
        out_path = config.output_dir / f"{puzzle_id}.json"
        puzzle = execute_puzzle_pipeline(
            puzzle_id=puzzle_id,
            news_date=news_date,
            news_provider=news_provider,
            creator_llm=creator_llm,
            player_llm=player_llm,
            policy=frozen_policy,
            output_puzzle_path=out_path,
            max_grid_search_nodes=config.max_grid_search_nodes,
            production_mode=config.production_mode,
        )
        puzzles.append(puzzle)

    return puzzles


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="orchestration.final_evaluation", description="Run 3-puzzle final evaluation")
    parser.add_argument("--config", required=True, help="Path to FinalEvalConfig JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg_path = Path(args.config)
    if not cfg_path.is_file():
        print(f"ERROR: Config not found: {cfg_path}", file=sys.stderr)
        return 1

    try:
        config = FinalEvalConfig.model_validate_json(cfg_path.read_text(encoding="utf-8"))
        puzzles = run_final_evaluation(
            config,
            GuardianProvider(NewsConfig()),
            GeminiLLMProvider(LLMConfig(model=config.llm_model)),
            GeminiLLMProvider(LLMConfig(model=config.llm_model)),
        )
    except Exception as exc:
        print(f"ERROR: Final evaluation failed: {exc}", file=sys.stderr)
        return 1

    print(f"Final evaluation complete: {[p.puzzle_id for p in puzzles]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
