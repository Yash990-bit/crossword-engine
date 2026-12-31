from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agents.llm.base import LLMConfig, LLMError
from agents.llm.gemini import GeminiLLMProvider
from agents.player_runner import run_all_personas
from agents.puzzle_assembler import assemble_puzzle
from evaluation.validator import validate_puzzle_file
from schemas.grid_solution import GridSolution
from schemas.news import NewsDayBundle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agents.player_cli", description="Simulate 3 personas playing a GridSolution")
    parser.add_argument("--grid-solution", required=True)
    parser.add_argument("--news-bundle", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--provider", default="gemini", choices=["gemini"])
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--max-turns", type=int, default=8)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None, llm_override=None) -> int:
    args = build_parser().parse_args(argv)
    gs_path = Path(args.grid_solution)
    nb_path = Path(args.news_bundle)
    out_path = Path(args.output)

    if not gs_path.is_file() or not nb_path.is_file():
        print("ERROR: grid-solution or news-bundle file not found.", file=sys.stderr)
        return 1

    try:
        solution = GridSolution.model_validate_json(gs_path.read_text(encoding="utf-8"))
        bundle = NewsDayBundle.model_validate_json(nb_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Invalid input JSON: {exc}", file=sys.stderr)
        return 1

    llm = llm_override or GeminiLLMProvider(LLMConfig(provider=args.provider, model=args.model))
    try:
        sessions = run_all_personas(solution, bundle, llm, max_turns=args.max_turns)
        puzzle = assemble_puzzle(solution, sessions)
    except (LLMError, ValueError) as exc:
        print(f"ERROR: Player simulation failed: {exc}", file=sys.stderr)
        return 1

    if not args.dry_run:
        if not args.overwrite and out_path.exists():
            print(f"ERROR: Output already exists: {out_path} (pass --overwrite)", file=sys.stderr)
            return 1
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(puzzle.model_dump_json(indent=2), encoding="utf-8")
        val = validate_puzzle_file(out_path)
        if not val.is_valid:
            print(f"ERROR: Final puzzle failed validation: {val.errors}", file=sys.stderr)
            return 1
        print(f"Saved valid Puzzle: {out_path}")

    summary = ", ".join(f"{p.persona}={p.words_solved}/8(gave_up={p.gave_up})" for p in puzzle.plays)
    print(f"Completed {puzzle.puzzle_id}: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
