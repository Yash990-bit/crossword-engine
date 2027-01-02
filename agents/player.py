from __future__ import annotations

import json

from pydantic import ValidationError

from agents.llm.base import LLMError, LLMProvider
from agents.personas import PersonaConfig
from schemas.player import PlayerGuess, PlayerTurnRequest


def parse_player_guess(raw_text: str) -> PlayerGuess:
    if not raw_text or not raw_text.strip():
        raise LLMError("Empty player LLM response")
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Invalid JSON from player LLM: {exc}") from exc
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0]
    try:
        return PlayerGuess.model_validate(data)
    except ValidationError as exc:
        raise LLMError(f"Player guess failed schema validation: {exc}") from exc


class PlayerAgent:
    def __init__(self, llm: LLMProvider, persona: PersonaConfig) -> None:
        self.llm = llm
        self.persona = persona

    def next_guess(self, request: PlayerTurnRequest) -> PlayerGuess:
        user_prompt = request.model_dump_json()
        raw = self.llm.generate_structured(self.persona.system_prompt, user_prompt)
        return parse_player_guess(raw)
