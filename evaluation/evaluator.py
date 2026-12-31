from __future__ import annotations

from datetime import datetime, timezone

from schemas.evaluation import (
    DifficultyStatus,
    OverallStatus,
    PersonaEvaluation,
    PuzzleEvaluation,
    WordDiagnostic,
    WordSignal,
)
from schemas.puzzle import PERSONA_MISS_LIMITS, PersonaType, Puzzle, WORD_COUNT


def classify_difficulty(words_solved: int) -> DifficultyStatus:
    if words_solved <= 4:
        return "too_hard"
    if words_solved <= 6:
        return "on_target"
    return "too_easy"


def evaluate_puzzle(puzzle: Puzzle, evaluation_id: str | None = None) -> PuzzleEvaluation:
    words_by_id = {w.id: w for w in puzzle.words}
    if len(words_by_id) != WORD_COUNT:
        raise ValueError(f"Expected {WORD_COUNT} unique words, got {len(words_by_id)}")

    personas_seen = [p.persona for p in puzzle.plays]
    if sorted(personas_seen) != sorted(PERSONA_MISS_LIMITS):
        raise ValueError("Puzzle must contain exactly one play per required persona")

    persona_evals: list[PersonaEvaluation] = []
    solved_by_word: dict[str, list[PersonaType]] = {wid: [] for wid in words_by_id}

    for play in puzzle.plays:
        solved_set: set[str] = set()
        correct_attempts = 0
        incorrect_attempts = 0
        streak = 0
        for att in play.attempts:
            if att.word not in words_by_id:
                raise ValueError(f"{play.persona}: unknown word {att.word}")
            if att.guess == words_by_id[att.word].answer:
                solved_set.add(att.word)
                correct_attempts += 1
                streak = 0
            else:
                incorrect_attempts += 1
                streak += 1

        if len(solved_set) != play.words_solved:
            raise ValueError(
                f"{play.persona}: stored words_solved={play.words_solved} != recalculated {len(solved_set)}"
            )

        for wid in solved_set:
            solved_by_word[wid].append(play.persona)

        status = classify_difficulty(play.words_solved)
        persona_evals.append(
            PersonaEvaluation(
                persona_id=play.persona,
                words_solved=play.words_solved,
                total_words=WORD_COUNT,
                solve_rate=round(play.words_solved / WORD_COUNT, 4),
                difficulty_status=status,
                gave_up=play.gave_up,
                total_attempts=len(play.attempts),
                correct_attempts=correct_attempts,
                incorrect_attempts=incorrect_attempts,
                final_consecutive_misses=streak,
            )
        )

    all_personas: list[PersonaType] = ["sports_fan", "entertainment_fan", "current_affairs_fan"]
    word_diags: list[WordDiagnostic] = []
    for w in puzzle.words:
        solvers = sorted(solved_by_word[w.id])
        missed = [p for p in all_personas if p not in solvers]
        sc = len(solvers)
        if sc == 3:
            sig: WordSignal = "solved_by_all"
        elif sc == 2:
            sig = "missed_by_one"
        elif sc == 1:
            sig = "missed_by_two"
        else:
            sig = "missed_by_all"

        word_diags.append(
            WordDiagnostic(
                word_id=w.id,
                topic=w.topic,
                answer_length=len(w.answer),
                solved_count=sc,
                solved_by=solvers,  # type: ignore[arg-type]
                missed_by=missed,
                clue=w.clue,
                source_url=w.source.url,
                difficulty_signal=sig,
            )
        )

    on_target = sum(1 for pe in persona_evals if pe.difficulty_status == "on_target")
    too_hard = sum(1 for pe in persona_evals if pe.difficulty_status == "too_hard")
    too_easy = sum(1 for pe in persona_evals if pe.difficulty_status == "too_easy")

    if on_target == 3:
        overall: OverallStatus = "all_on_target"
    elif too_hard == 3:
        overall = "too_hard"
    elif too_easy == 3:
        overall = "too_easy"
    else:
        overall = "mixed"

    return PuzzleEvaluation(
        evaluation_id=evaluation_id or f"eval-{puzzle.puzzle_id}",
        puzzle_id=puzzle.puzzle_id,
        news_date=puzzle.news_date,
        total_words=WORD_COUNT,
        persona_evaluations=persona_evals,
        word_diagnostics=word_diags,
        on_target_count=on_target,
        too_hard_count=too_hard,
        too_easy_count=too_easy,
        overall_status=overall,
        evaluated_at=datetime.now(timezone.utc),
    )
