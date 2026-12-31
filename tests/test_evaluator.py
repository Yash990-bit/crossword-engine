import json
from pathlib import Path

from evaluation.evaluator import classify_difficulty, evaluate_puzzle
from schemas.puzzle import Puzzle

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_puzzle.json"


def test_difficulty_thresholds() -> None:
    assert classify_difficulty(0) == "too_hard"
    assert classify_difficulty(4) == "too_hard"
    assert classify_difficulty(5) == "on_target"
    assert classify_difficulty(6) == "on_target"
    assert classify_difficulty(7) == "too_easy"
    assert classify_difficulty(8) == "too_easy"


def test_evaluate_sample_puzzle_all_on_target() -> None:
    puzzle = Puzzle.model_validate_json(SAMPLE_PATH.read_text(encoding="utf-8"))
    ev = evaluate_puzzle(puzzle)
    assert ev.overall_status == "all_on_target"
    assert ev.on_target_count == 3
    assert len(ev.word_diagnostics) == 8

    # 2D (WICKET), 5D (MEDAL), 1D (TRAILER) were solved by all 3 personas in sample_puzzle.json
    diag_map = {d.word_id: d for d in ev.word_diagnostics}
    assert diag_map["2D"].difficulty_signal == "solved_by_all"
    assert diag_map["4D"].difficulty_signal == "missed_by_two"


def test_evaluate_puzzle_is_deterministic() -> None:
    puzzle = Puzzle.model_validate_json(SAMPLE_PATH.read_text(encoding="utf-8"))
    e1 = evaluate_puzzle(puzzle).model_dump(exclude={"evaluated_at"})
    e2 = evaluate_puzzle(puzzle).model_dump(exclude={"evaluated_at"})
    assert e1 == e2
