from __future__ import annotations

from schemas.evaluation import LearningFeedback, PolicyAdjustment, PuzzleEvaluation
from schemas.policy import CreatorPolicy


def _clamp(val: float) -> float:
    return round(min(1.0, max(0.0, val)), 4)


class LearningController:
    """Deterministic CreatorPolicy update controller (never modifies Player)."""

    def compute_update(
        self,
        evaluation: PuzzleEvaluation,
        policy: CreatorPolicy,
        new_lessons: list[str] | None = None,
    ) -> tuple[LearningFeedback, CreatorPolicy]:
        statuses = {pe.persona_id: pe.difficulty_status for pe in evaluation.persona_evaluations}
        hard_words = [wd.word_id for wd in evaluation.word_diagnostics if wd.difficulty_signal == "missed_by_all"]
        easy_words = [wd.word_id for wd in evaluation.word_diagnostics if wd.difficulty_signal == "solved_by_all"]
        merged_lessons = list(policy.lessons)
        added_lessons: list[str] = []
        for lesson in new_lessons or []:
            clean = lesson.strip()
            if clean and clean not in merged_lessons:
                merged_lessons.append(clean)
                added_lessons.append(clean)
        merged_lessons = merged_lessons[-10:]

        delta = 0.0
        reason = ""
        strength = "moderate"
        if evaluation.overall_status == "too_hard":
            delta = 0.08
            reason = "All three personas solved <=4 words; increasing familiarity and clue directness/specificity."
            strength = "strong"
        elif evaluation.overall_status == "too_easy":
            delta = -0.08
            reason = "All three personas solved >=7 words; decreasing familiarity and clue directness/specificity."
            strength = "strong"
        elif evaluation.overall_status == "all_on_target":
            feedback = LearningFeedback(
                evaluation_id=evaluation.evaluation_id,
                overall_status=evaluation.overall_status,
                persona_statuses=statuses,
                hard_words=hard_words,
                easy_words=easy_words,
                recommended_adjustments=[],
                evidence=["All three personas solved 5-6 words."],
                evidence_strength="strong",
                update_justified=bool(added_lessons),
                no_update_reason=None if added_lessons else "All three personas achieved 5-6 target.",
                lessons_learned=added_lessons,
            )
            if added_lessons:
                policy = policy.model_copy(
                    update={
                        "metadata": policy.metadata.model_copy(
                            update={
                                "revision": policy.metadata.revision + 1,
                                "last_updated_round": policy.metadata.last_updated_round + 1,
                            }
                        ),
                        "lessons": merged_lessons,
                    }
                )
            return feedback, policy
        else:
            # Mixed outcomes: only nudge if >=2 personas agree and 0 oppose
            if evaluation.too_hard_count >= 2 and evaluation.too_easy_count == 0:
                delta = 0.04
                reason = f"{evaluation.too_hard_count}/3 personas found puzzle too hard with 0 too_easy."
            elif evaluation.too_easy_count >= 2 and evaluation.too_hard_count == 0:
                delta = -0.04
                reason = f"{evaluation.too_easy_count}/3 personas found puzzle too easy with 0 too_hard."
            else:
                feedback = LearningFeedback(
                    evaluation_id=evaluation.evaluation_id,
                    overall_status=evaluation.overall_status,
                    persona_statuses=statuses,
                    hard_words=hard_words,
                    easy_words=easy_words,
                    recommended_adjustments=[],
                    evidence=[f"Mixed outcomes: hard={evaluation.too_hard_count}, on_target={evaluation.on_target_count}, easy={evaluation.too_easy_count}."],
                    evidence_strength="weak",
                    update_justified=bool(added_lessons),
                    no_update_reason=None if added_lessons else "Mixed outcomes without consistent directional evidence.",
                    lessons_learned=added_lessons,
                )
                if added_lessons:
                    policy = policy.model_copy(
                        update={
                            "metadata": policy.metadata.model_copy(
                                update={
                                    "revision": policy.metadata.revision + 1,
                                    "last_updated_round": policy.metadata.last_updated_round + 1,
                                }
                            ),
                            "lessons": merged_lessons,
                        }
                    )
                return feedback, policy

        adjustments: list[PolicyAdjustment] = []
        new_diff = policy.difficulty.model_copy()
        for field_name in ("word_familiarity", "clue_directness", "clue_specificity"):
            old_v = getattr(policy.difficulty, field_name)
            new_v = _clamp(old_v + delta)
            if new_v != old_v:
                setattr(new_diff, field_name, new_v)
                adjustments.append(
                    PolicyAdjustment(
                        field=f"difficulty.{field_name}",
                        old_value=old_v,
                        new_value=new_v,
                        reason=reason,
                    )
                )

        if not adjustments:
            feedback = LearningFeedback(
                evaluation_id=evaluation.evaluation_id,
                overall_status=evaluation.overall_status,
                persona_statuses=statuses,
                hard_words=hard_words,
                easy_words=easy_words,
                recommended_adjustments=[],
                evidence=[reason],
                evidence_strength=strength,  # type: ignore[arg-type]
                update_justified=False,
                no_update_reason="Parameters already at schema boundary.",
            )
            return feedback, policy

        updated_policy = policy.model_copy(
            update={
                "metadata": policy.metadata.model_copy(
                    update={
                        "revision": policy.metadata.revision + 1,
                        "last_updated_round": policy.metadata.last_updated_round + 1,
                    }
                ),
                "difficulty": new_diff,
                "lessons": merged_lessons,
            }
        )
        feedback = LearningFeedback(
            evaluation_id=evaluation.evaluation_id,
            overall_status=evaluation.overall_status,
            persona_statuses=statuses,
            hard_words=hard_words,
            easy_words=easy_words,
            recommended_adjustments=adjustments,
            evidence=[reason],
            evidence_strength=strength,  # type: ignore[arg-type]
            update_justified=True,
            lessons_learned=added_lessons,
        )
        return feedback, updated_policy
