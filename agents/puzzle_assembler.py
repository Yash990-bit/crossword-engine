from __future__ import annotations

from schemas.grid_solution import GridSolution
from schemas.player import PlayerSessionResult
from schemas.puzzle import PersonaPlay, Puzzle, Word


def assemble_puzzle(
    solution: GridSolution,
    session_results: list[PlayerSessionResult],
) -> Puzzle:
    words = [
        Word(
            id=w.id,
            direction=w.direction,
            row=w.row,
            col=w.col,
            answer=w.answer,
            clue=w.clue,
            topic=w.topic,
            source=w.source,
        )
        for w in solution.words
    ]
    plays = [
        PersonaPlay(
            persona=r.persona,
            attempts=r.attempts,
            gave_up=r.gave_up,
            words_solved=r.words_solved,
        )
        for r in session_results
    ]
    return Puzzle(
        puzzle_id=solution.puzzle_id,
        news_date=solution.news_date,
        grid=solution.grid,
        words=words,
        plays=plays,
    )
