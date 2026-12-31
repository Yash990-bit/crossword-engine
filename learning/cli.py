from __future__ import annotations

import argparse
import sys
from pathlib import Path

from evaluation.evaluator import evaluate_puzzle
from learning.controller import LearningController
from learning.improvement_log import ImprovementLogger
from learning.policy_store import PolicyStore
from schemas.evaluation import ImprovementLogEntry
from schemas.puzzle import Puzzle


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="learning.cli", description="Evaluate a Puzzle and update CreatorPolicy")
    sub = parser.add_subparsers(dest="command", required=True)
    ev = sub.add_parser("evaluate", help="Evaluate a completed Puzzle JSON")
    ev.add_argument("--puzzle", required=True, help="Path to completed Puzzle JSON")
    ev.add_argument("--policy-path", default="policies/creator_policy.json")
    ev.add_argument("--log-path", default="logs/improvement_log.jsonl")
    ev.add_argument("--dry-run", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    p_path = Path(args.puzzle)
    if not p_path.is_file():
        print(f"ERROR: Puzzle file not found: {p_path}", file=sys.stderr)
        return 1

    try:
        puzzle = Puzzle.model_validate_json(p_path.read_text(encoding="utf-8"))
        evaluation = evaluate_puzzle(puzzle)
    except Exception as exc:
        print(f"ERROR: Invalid puzzle or evaluation failure: {exc}", file=sys.stderr)
        return 1

    store = PolicyStore(args.policy_path)
    logger = ImprovementLogger(args.log_path)
    if not args.dry_run and logger.has_evaluation(evaluation.evaluation_id):
        print(f"ERROR: Evaluation {evaluation.evaluation_id} already applied.", file=sys.stderr)
        return 1

    policy = store.load()
    feedback, updated_policy = LearningController().compute_update(evaluation, policy)

    entry = ImprovementLogEntry(
        evaluation_id=evaluation.evaluation_id,
        puzzle_id=evaluation.puzzle_id,
        news_date=evaluation.news_date,
        previous_revision=policy.metadata.revision,
        new_revision=updated_policy.metadata.revision,
        persona_solved={pe.persona_id: pe.words_solved for pe in evaluation.persona_evaluations},
        persona_statuses=feedback.persona_statuses,
        overall_status=evaluation.overall_status,
        hard_words=feedback.hard_words,
        easy_words=feedback.easy_words,
        changed_fields=feedback.recommended_adjustments,
        update_applied=feedback.update_justified,
        reason=feedback.no_update_reason or (feedback.evidence[0] if feedback.evidence else ""),
    )

    if not args.dry_run:
        if feedback.update_justified:
            store.save(updated_policy)
        logger.append(entry)

    print(
        f"Evaluated {puzzle.puzzle_id}: status={evaluation.overall_status}, "
        f"update_applied={feedback.update_justified}, rev={policy.metadata.revision}->{updated_policy.metadata.revision}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
