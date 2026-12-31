from __future__ import annotations

import re

from agents.llm.base import LLMError, LLMProvider
from agents.persona_context import build_persona_news_context
from agents.personas import PERSONAS
from agents.player import PlayerAgent
from agents.player_view import build_player_view, reveal_word_in_grid
from schemas.grid_solution import GridSolution
from schemas.news import NewsDayBundle
from schemas.player import PlayerSessionResult, PlayerTurnRequest
from schemas.puzzle import Attempt, PersonaType


def normalize_guess(raw_guess: str) -> str:
    if not raw_guess or not raw_guess.strip():
        return ""
    return re.sub(r"[^A-Z]", "", raw_guess.upper())


def play_persona_session(
    solution: GridSolution,
    bundle: NewsDayBundle,
    persona_id: PersonaType,
    llm: LLMProvider,
    max_turns: int = 8,
) -> PlayerSessionResult:
    if solution.news_date != bundle.news_date:
        raise ValueError(f"Date mismatch: solution {solution.news_date} != bundle {bundle.news_date}")

    persona = PERSONAS[persona_id]
    agent = PlayerAgent(llm=llm, persona=persona)
    puzzle_view = build_player_view(solution)
    news_context = build_persona_news_context(bundle, persona)

    words_by_id = {w.id: w for w in solution.words}
    attempts: list[Attempt] = []
    attempted_ids: list[str] = []
    solved_ids: list[str] = []
    consecutive_misses = 0
    gave_up = False
    turn = 0

    while len(attempted_ids) < len(solution.words) and turn < max_turns:
        if consecutive_misses >= persona.miss_limit:
            gave_up = True
            break

        turn += 1
        req = PlayerTurnRequest(
            persona=persona_id,
            puzzle_view=puzzle_view,
            news_context=news_context,
            attempted_word_ids=list(attempted_ids),
            consecutive_misses=consecutive_misses,
            solved_word_ids=list(solved_ids),
            turn_number=turn,
        )
        guess_obj = None
        for _ in range(3):
            try:
                candidate_guess = agent.next_guess(req)
            except LLMError:
                continue
            if candidate_guess.word_id in words_by_id and candidate_guess.word_id not in attempted_ids:
                guess_obj = candidate_guess
                break
        if guess_obj is None:
            next_unattempted = next(wid for wid in words_by_id if wid not in attempted_ids)
            from schemas.player import PlayerGuess
            guess_obj = PlayerGuess(word_id=next_unattempted, guess="")

        norm_guess = normalize_guess(guess_obj.guess)
        target_word = words_by_id[guess_obj.word_id]
        attempts.append(Attempt(word=guess_obj.word_id, guess=norm_guess))
        attempted_ids.append(guess_obj.word_id)

        if norm_guess == target_word.answer:
            solved_ids.append(guess_obj.word_id)
            consecutive_misses = 0
            new_grid = reveal_word_in_grid(puzzle_view.grid, target_word)
            puzzle_view = puzzle_view.model_copy(update={"grid": new_grid})
        else:
            consecutive_misses += 1
            if consecutive_misses >= persona.miss_limit:
                gave_up = True
                break

    return PlayerSessionResult(
        persona=persona_id,
        attempts=attempts,
        gave_up=gave_up,
        words_solved=len(set(solved_ids)),
        final_consecutive_misses=consecutive_misses,
        session_status="completed",
    )
