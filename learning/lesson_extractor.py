from __future__ import annotations

import json

from agents.llm.base import LLMError, LLMProvider
from schemas.evaluation import PuzzleEvaluation
from schemas.puzzle import Puzzle

LESSON_SYSTEM_PROMPT = """You are a crossword difficulty analyst.
Given a completed puzzle's clues, answers, which personas solved each word, and the wrong guesses made,
write 1 to 3 concise, actionable lessons for the puzzle creator to aim for 5-6 solved out of 8 per persona.
Examples:
- "Avoid obscure surnames from minor stories; use recognizable everyday nouns."
- "Include 3-4 widely known headline words so sports_fan does not hit its 3-miss limit early."
- "Give slightly more specific context in entertainment clues so non-fans can infer them."
Return ONLY valid JSON: {"lessons": ["lesson 1", "lesson 2"]}
"""


def _deterministic_fallback_lessons(puzzle: Puzzle, evaluation: PuzzleEvaluation) -> list[str]:
    lessons: list[str] = []
    words_by_id = {w.id: w for w in puzzle.words}
    missed_all = [
        words_by_id[wd.word_id]
        for wd in evaluation.word_diagnostics
        if wd.difficulty_signal == "missed_by_all" and wd.word_id in words_by_id
    ]
    if missed_all:
        topics = sorted({w.topic for w in missed_all})
        lessons.append(
            f"Words missed by all personas ({', '.join(w.answer for w in missed_all[:3])}) "
            f"in {', '.join(topics)}: prefer more familiar vocabulary and clearer clues."
        )
    for pe in evaluation.persona_evaluations:
        if pe.difficulty_status == "too_hard" and pe.gave_up:
            lessons.append(
                f"{pe.persona_id} gave up at {pe.words_solved}/8; ensure more accessible headline-solvable words."
            )
            break
    if evaluation.overall_status == "too_easy":
        lessons.append("All personas solved 7-8 words; tighten clue directness slightly for challenge.")
    return lessons[:3]


def extract_lessons(
    puzzle: Puzzle,
    evaluation: PuzzleEvaluation,
    llm: LLMProvider | None = None,
) -> list[str]:
    if llm is None:
        return _deterministic_fallback_lessons(puzzle, evaluation)

    words_by_id = {w.id: w for w in puzzle.words}
    wrong_by_word: dict[str, list[str]] = {}
    for play in puzzle.plays:
        for att in play.attempts:
            if att.guess != words_by_id[att.word].answer:
                label = att.guess if att.guess else "<empty>"
                wrong_by_word.setdefault(att.word, []).append(f"{play.persona}:{label}")

    rows = []
    for wd in evaluation.word_diagnostics:
        w = words_by_id[wd.word_id]
        rows.append(
            {
                "id": wd.word_id,
                "topic": wd.topic,
                "answer": w.answer,
                "clue": wd.clue,
                "solved_by": wd.solved_by,
                "wrong_guesses": wrong_by_word.get(wd.word_id, []),
            }
        )

    payload = {
        "puzzle_id": puzzle.puzzle_id,
        "news_date": puzzle.news_date.isoformat(),
        "persona_solved": {pe.persona_id: pe.words_solved for pe in evaluation.persona_evaluations},
        "words": rows,
    }
    try:
        raw = llm.generate_structured(LESSON_SYSTEM_PROMPT, json.dumps(payload))
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if len(lines) >= 2:
                cleaned = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:]).strip()
        data = json.loads(cleaned)
        raw_lessons = data.get("lessons", [])
        if isinstance(raw_lessons, list):
            lessons = [str(x).strip() for x in raw_lessons if str(x).strip()][:3]
            if lessons:
                return lessons
    except (LLMError, json.JSONDecodeError, TypeError, AttributeError):
        pass

    return _deterministic_fallback_lessons(puzzle, evaluation)
