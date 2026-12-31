from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

from crossword.grid_engine import GridEngine, GridEngineConfig
from schemas.candidates import CandidatePool


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crossword.cli", description="Build 9x9 crossword grid from CandidatePool")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="Build a GridSolution")
    b.add_argument("--candidate-pool", required=True, help="Path to CandidatePool JSON")
    b.add_argument("--puzzle-id", required=True, help="Puzzle ID (e.g. training-1)")
    b.add_argument("--output", default=None, help="Optional explicit output path")
    b.add_argument("--max-search-nodes", type=int, default=50000)
    b.add_argument("--max-solutions", type=int, default=5)
    b.add_argument("--overwrite", action="store_true")
    b.add_argument("--dry-run", action="store_true")
    return parser


def _atomic_write(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    pool_path = Path(args.candidate_pool)
    if not pool_path.is_file():
        print(f"ERROR: CandidatePool file not found: {pool_path}", file=sys.stderr)
        return 1

    try:
        pool = CandidatePool.model_validate_json(pool_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"ERROR: Invalid CandidatePool: {exc}", file=sys.stderr)
        return 1

    config = GridEngineConfig(
        max_search_nodes=args.max_search_nodes,
        max_solutions=args.max_solutions,
    )
    result = GridEngine(config).build(pool, puzzle_id=args.puzzle_id)
    if not result.success or result.solution is None:
        print(f"ERROR: {result.failure_category}: {result.diagnostics}", file=sys.stderr)
        return 1

    if not args.dry_run:
        out_path = (
            Path(args.output)
            if args.output
            else Path("data/grid_solutions") / pool.news_date.isoformat() / f"{args.puzzle_id}.json"
        )
        if not args.overwrite and out_path.exists():
            print(f"ERROR: Output already exists: {out_path} (pass --overwrite)", file=sys.stderr)
            return 1
        _atomic_write(out_path, result.solution.model_dump_json(indent=2))
        print(f"Saved GridSolution: {out_path}")

    print(
        f"Built {args.puzzle_id} ({pool.news_date.isoformat()}) | "
        f"nodes={result.nodes_explored}, backtracks={result.backtracks}, "
        f"score={result.solution.solver_metadata.grid_score}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
