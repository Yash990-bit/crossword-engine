from __future__ import annotations

import json

from pydantic import ValidationError

from agents.llm.base import LLMError, LLMExtractionResponse


def parse_extraction_response(raw_text: str) -> LLMExtractionResponse:
    if not raw_text or not raw_text.strip():
        raise LLMError("Empty LLM response")
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2:
            cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Invalid JSON from LLM: {exc}") from exc

    try:
        return LLMExtractionResponse.model_validate(data)
    except ValidationError as exc:
        raise LLMError(f"LLM response failed schema validation: {exc}") from exc
