from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from agents.persona_context import PersonaNewsContext
from agents.player_view import PlayerPuzzleView
from schemas.puzzle import Attempt, PersonaType


class PlayerTurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona: PersonaType
    puzzle_view: PlayerPuzzleView
    news_context: PersonaNewsContext
    attempted_word_ids: list[str]
    consecutive_misses: int = Field(ge=0)
    solved_word_ids: list[str]
    turn_number: int = Field(ge=1)
    wrong_guesses_by_word: dict[str, list[str]] = Field(default_factory=dict)


class PlayerGuess(BaseModel):
    model_config = ConfigDict(extra="forbid")

    word_id: str = Field(min_length=1)
    guess: str


class PlayerSessionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    persona: PersonaType
    attempts: list[Attempt]
    gave_up: bool
    words_solved: int = Field(ge=0, le=8)
    final_consecutive_misses: int = Field(ge=0)
    session_status: str = "completed"
