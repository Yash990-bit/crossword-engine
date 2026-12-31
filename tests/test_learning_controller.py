import copy
import json
from pathlib import Path

from agents.personas import PERSONAS
from evaluation.evaluator import evaluate_puzzle
from learning.controller import LearningController
from schemas.policy import CreatorPolicy
from schemas.puzzle import Puzzle

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_puzzle.json"


def _make_puzzle_with_scores(sp: int, ent: int, ca: int) -> Puzzle:
    data = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    words = data["words"]
    limits = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}
    counts = {"sports_fan": sp, "entertainment_fan": ent, "current_affairs_fan": ca}
    for play in data["plays"]:
        p = play["persona"]
        k = counts[p]
        attempts = [{"word": words[i]["id"], "guess": words[i]["answer"]} for i in range(k)]
        misses = 0
        for i in range(k, 8):
            if misses >= limits[p]:
                break
            attempts.append({"word": words[i]["id"], "guess": ""})
            misses += 1
        play["attempts"] = attempts
        play["words_solved"] = k
        play["gave_up"] = misses >= limits[p]
    return Puzzle.model_validate(data)


def test_all_too_hard_increases_familiarity_and_directness() -> None:
    puzzle = _make_puzzle_with_scores(2, 3, 4)
    ev = evaluate_puzzle(puzzle)
    assert ev.overall_status == "too_hard"
    fb, new_pol = LearningController().compute_update(ev, CreatorPolicy())
    assert fb.update_justified is True
    assert new_pol.metadata.revision == 1
    assert new_pol.difficulty.word_familiarity > 0.5
    assert new_pol.difficulty.clue_directness > 0.5


def test_all_too_easy_decreases_familiarity_and_directness() -> None:
    puzzle = _make_puzzle_with_scores(7, 8, 7)
    ev = evaluate_puzzle(puzzle)
    assert ev.overall_status == "too_easy"
    fb, new_pol = LearningController().compute_update(ev, CreatorPolicy())
    assert fb.update_justified is True
    assert new_pol.metadata.revision == 1
    assert new_pol.difficulty.word_familiarity < 0.5


def test_all_on_target_is_noop() -> None:
    puzzle = _make_puzzle_with_scores(5, 6, 5)
    ev = evaluate_puzzle(puzzle)
    fb, new_pol = LearningController().compute_update(ev, CreatorPolicy())
    assert fb.update_justified is False
    assert new_pol.metadata.revision == 0


def test_mixed_opposing_outcomes_is_noop() -> None:
    puzzle = _make_puzzle_with_scores(3, 5, 7)
    ev = evaluate_puzzle(puzzle)
    assert ev.overall_status == "mixed"
    fb, new_pol = LearningController().compute_update(ev, CreatorPolicy())
    assert fb.update_justified is False
    assert new_pol.metadata.revision == 0


def test_player_personas_remain_unchanged() -> None:
    assert PERSONAS["sports_fan"].miss_limit == 3
    assert PERSONAS["entertainment_fan"].miss_limit == 4
    assert PERSONAS["current_affairs_fan"].miss_limit == 6
