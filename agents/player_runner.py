from __future__ import annotations

from agents.llm.base import LLMProvider
from agents.player_session import play_persona_session
from schemas.grid_solution import GridSolution
from schemas.news import NewsDayBundle
from schemas.player import PlayerSessionResult
from schemas.puzzle import PersonaType

PERSONA_ORDER: tuple[PersonaType, ...] = (
    "sports_fan",
    "entertainment_fan",
    "current_affairs_fan",
)


def run_all_personas(
    solution: GridSolution,
    bundle: NewsDayBundle,
    llm: LLMProvider,
    max_turns: int = 8,
) -> list[PlayerSessionResult]:
    results: list[PlayerSessionResult] = []
    for persona_id in PERSONA_ORDER:
        res = play_persona_session(
            solution=solution,
            bundle=bundle,
            persona_id=persona_id,
            llm=llm,
            max_turns=max_turns,
        )
        results.append(res)
    return results
