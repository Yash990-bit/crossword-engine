import json
from pathlib import Path

from crossword.connectivity import (
    check_white_cell_connectivity,
    check_word_intersection_connectivity,
)
from crossword.numbering import extract_numbered_runs
from crossword.placement import PlacedWord

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_puzzle.json"


def test_numbering_matches_sample_puzzle() -> None:
    sample = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    runs = extract_numbered_runs(sample["grid"])
    assert len(runs) == 8
    for w in sample["words"]:
        run = runs[w["id"]]
        assert run.direction == w["direction"]
        assert run.row == w["row"]
        assert run.col == w["col"]
        assert run.answer == w["answer"]


def test_shared_number_for_across_and_down() -> None:
    grid = [
        "CAT######",
        "A########",
        "R########",
        "#########",
        "#########",
        "#########",
        "#########",
        "#########",
        "#########",
    ]
    runs = extract_numbered_runs(grid)
    assert "1A" in runs and "1D" in runs
    assert runs["1A"].answer == "CAT"
    assert runs["1D"].answer == "CAR"


def test_connectivity_checks() -> None:
    sample = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    assert check_white_cell_connectivity(sample["grid"]) is True

    placements = [
        PlacedWord(w["id"], w["answer"], w["direction"], w["row"] - 1, w["col"] - 1)
        for w in sample["words"]
    ]
    rep = check_word_intersection_connectivity(placements)
    assert rep.word_graph_connected is True
    assert rep.word_components == 1
    assert rep.intersections >= 7


def test_disconnected_words_detected() -> None:
    p1 = PlacedWord("1", "CAT", "across", 0, 0)
    p2 = PlacedWord("2", "DOG", "across", 5, 5)
    rep = check_word_intersection_connectivity([p1, p2])
    assert rep.word_graph_connected is False
    assert rep.word_components == 2
