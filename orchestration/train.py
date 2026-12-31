from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agents.llm.base import LLMConfig
from agents.llm.gemini import GeminiLLMProvider
from news.config import NewsConfig
from news.providers.guardian import GuardianProvider
from orchestration.config import TrainingConfig
from orchestration.training_runner import TrainingRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="orchestration.train", description="Run 5-round crossword training")
    parser.add_argument("--config", required=True, help="Path to TrainingConfig JSON")
    parser.add_argument("--resume", action="store_true", help="Resume from saved RunState")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg_path = Path(args.config)
    if not cfg_path.is_file():
        print(f"ERROR: Config not found: {cfg_path}", file=sys.stderr)
        return 1

    try:
        config = TrainingConfig.model_validate_json(cfg_path.read_text(encoding="utf-8"))
        news_provider = GuardianProvider(NewsConfig())
        creator_llm = GeminiLLMProvider(LLMConfig(model=config.llm_model))
        player_llm = GeminiLLMProvider(LLMConfig(model=config.llm_model))
        state = TrainingRunner(config, news_provider, creator_llm, player_llm).run(resume=args.resume)
    except Exception as exc:
        print(f"ERROR: Training failed: {exc}", file=sys.stderr)
        return 1

    print(
        f"Training complete ({len(state.completed_rounds)}/5 rounds). "
        f"Policy revisions: {state.policy_revisions}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
