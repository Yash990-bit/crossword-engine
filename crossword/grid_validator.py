from __future__ import annotations

import re
from dataclasses import dataclass, field

from crossword.connectivity import (
    check_white_cell_connectivity,
    check_word_intersection_connectivity,
)
from crossword.numbering import extract_numbered_runs
from crossword.placement import PlacedWord
from schemas.grid_solution import GridSolution
from schemas.puzzle import GRID_SIZE, WORD_COUNT


@dataclass
class GridValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    intersections: int = 0


def validate_grid_solution(solution: GridSolution) -> GridValidationResult:
    errors: list[str] = []
    g = solution.grid

    if len(g) != GRID_SIZE or any(
        len(r) != GRID_SIZE or not re.fullmatch(r"[A-Z#]+", r) for r in g
    ):
        return GridValidationResult(valid=False, errors=["grid must be 9 strings of 9 characters, A-Z or #"])

    runs = extract_numbered_runs(g)
    words_by_id = {w.id: w for w in solution.words}
    if len(solution.words) != WORD_COUNT or len(words_by_id) != WORD_COUNT:
        errors.append(f"need exactly {WORD_COUNT} words with unique ids")

    listed = {k: (w.direction, w.row, w.col, w.answer) for k, w in words_by_id.items()}
    extracted = {k: (v.direction, v.row, v.col, v.answer) for k, v in runs.items()}

    for k in extracted.keys() | listed.keys():
        if extracted.get(k) != listed.get(k):
            errors.append(f"{k}: grid has {extracted.get(k)}, words has {listed.get(k)}")

    if not check_white_cell_connectivity(g):
        errors.append("white cells are not all connected")

    placements = [
        PlacedWord(
            candidate_id="",
            answer=w.answer,
            direction=w.direction,
            row=w.row - 1,
            col=w.col - 1,
        )
        for w in solution.words
    ]
    conn = check_word_intersection_connectivity(placements)
    if not conn.word_graph_connected:
        errors.append(f"word intersection graph has {conn.word_components} components (expected 1)")

    for w in solution.words:
        if len(w.answer) < 3:
            errors.append(f"{w.id}: answer shorter than 3 letters")
        if w.answer.lower() in re.sub(r"[^a-z]", "", w.clue.lower()):
            errors.append(f"{w.id}: clue contains the answer")
        if w.source.published_date != solution.news_date:
            errors.append(f"{w.id}: source published_date != news_date")

    return GridValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        intersections=conn.intersections,
    )
