from __future__ import annotations

from collections import Counter

from schemas.candidates import CrosswordCandidate
from schemas.policy import CreatorPolicy


def score_candidate(
    candidate: CrosswordCandidate,
    policy: CreatorPolicy,
    article_counts: Counter[str],
) -> float:
    topic_mult = getattr(policy.topic_weights, candidate.topic, 0.25)
    # Prefer 4-7 letter words for 9x9 crossword crossings
    length_score = 1.0 if 4 <= candidate.word_length <= 7 else 0.7
    # Penalize over-using a single source article
    diversity_penalty = 1.0 / (1.0 + 0.35 * article_counts[candidate.source.article_id])
    # Combine deterministically and clamp to [0.0, 1.0]
    raw = (0.45 * length_score + 0.35 * topic_mult + 0.20) * diversity_penalty
    return round(min(1.0, max(0.0, raw)), 4)


def rank_candidates(
    candidates: list[CrosswordCandidate],
    policy: CreatorPolicy,
) -> list[CrosswordCandidate]:
    article_counts: Counter[str] = Counter()
    scored: list[CrosswordCandidate] = []
    # Sort deterministically by candidate_id first so tie-breaking is reproducible
    for cand in sorted(candidates, key=lambda c: c.candidate_id):
        s = score_candidate(cand, policy, article_counts)
        article_counts[cand.source.article_id] += 1
        scored.append(cand.model_copy(update={"quality_score": s}))

    scored.sort(key=lambda c: (-c.quality_score, c.candidate_id))
    return scored
