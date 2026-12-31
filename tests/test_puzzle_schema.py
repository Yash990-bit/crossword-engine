import copy
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas.puzzle import Puzzle

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_puzzle.json"


@pytest.fixture
def sample_data() -> dict:
    return json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))


def test_sample_json_parses_successfully(sample_data: dict) -> None:
    puzzle = Puzzle.model_validate(sample_data)
    assert puzzle.puzzle_id == "final-1"
    assert len(puzzle.words) == 8
    assert len(puzzle.plays) == 3


def test_valid_grid_accepted(sample_data: dict) -> None:
    puzzle = Puzzle.model_validate(sample_data)
    assert len(puzzle.grid) == 9
    assert all(len(row) == 9 for row in puzzle.grid)


def test_invalid_grid_dimensions_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["grid"] = bad["grid"][:8]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_grid_characters_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["grid"][0] = "t#####W##"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_incorrect_word_count_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"] = bad["words"][:7]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_duplicate_word_ids_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][1]["id"] = bad["words"][0]["id"]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_duplicate_answers_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][1]["answer"] = bad["words"][0]["answer"]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_direction_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["direction"] = "diagonal"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_topic_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["topic"] = "science"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_lowercase_answer_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["answer"] = "trailer"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_short_answer_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["answer"] = "TR"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_coordinates_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["row"] = 0
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_dates_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["news_date"] = "30-12-2026"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_source_date_mismatch_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["source"]["published_date"] = "2026-12-29"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_url_prefix_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["source"]["url"] = "ftp://example.com/news"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_clue_answer_leakage_detected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["words"][0]["clue"] = "A new trailer for the space drama"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_persona_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"][0]["persona"] = "gamer_fan"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_missing_persona_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"] = bad["plays"][:2]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_duplicate_persona_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"][1]["persona"] = bad["plays"][0]["persona"]
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_invalid_word_reference_in_attempts_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"][0]["attempts"][0]["word"] = "99A"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_incorrect_words_solved_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"][0]["words_solved"] = 6
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_incorrect_gave_up_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["plays"][0]["gave_up"] = False
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_continuing_after_give_up_limit_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    # sports_fan has limit 3 and already hit 3 misses at the end of sample attempts
    bad["plays"][0]["attempts"].append({"word": "2D", "guess": "WICKET"})
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)


def test_unexpected_extra_fields_rejected(sample_data: dict) -> None:
    bad = copy.deepcopy(sample_data)
    bad["unexpected_field"] = "not_allowed"
    with pytest.raises(ValidationError):
        Puzzle.model_validate(bad)
