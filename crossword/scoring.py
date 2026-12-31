from __future__ import annotations

from crossword.connectivity import check_word_intersection_connectivity
from crossword.placement import PlacedWord
from schemas.candidates import CrosswordCandidate


def score_grid_layout(
    placements: list[PlacedWord],
    candidates_by_id: dict[str, CrosswordCandidate],
) -> float:
    conn = check_word_intersection_connectivity(placements)
    avg_quality = sum(candidates_by_id[p.candidate_id].quality_score for p in placements) / max(1, len(placements))
    topics = {candidates_by_id[p.candidate_id].topic for p in placements}
    sources = {candidates_by_id[p.candidate_id].source.article_id for p in placements}

    # Normalized components: crossings (up to 12), candidate quality, topic & source diversity
    crossing_score = min(1.0, conn.intersections / 12.0)
    topic_score = len(topics) / 3.0
    source_score = len(sources) / len(placements)

    total = 0.40 * avg_quality + 0.30 * crossing_score + 0.15 * min(1.0, topic_score) + 0.15 * source_score
    return round(total, 4)
