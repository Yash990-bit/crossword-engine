from datetime import date

from agents.candidate_ranker import rank_candidates
from schemas.candidates import CrosswordCandidate
from schemas.policy import CreatorPolicy, TopicWeights


def _cand(cid: str, answer: str, topic: str, art_id: str) -> CrosswordCandidate:
    return CrosswordCandidate(
        candidate_id=cid,
        answer=answer,
        original_form=answer.lower(),
        clue=f"Clue for {cid}",
        topic=topic,
        source={
            "article_id": art_id,
            "title": "Title",
            "url": f"https://example.com/{art_id}",
            "published_date": date(2026, 12, 30),
            "source_name": "The Guardian",
        },
        evidence={"evidence_quote": f"Quote {answer}", "evidence_scope": "headline"},
        word_length=len(answer),
    )


def test_ranker_applies_topic_weights_and_diversity() -> None:
    policy = CreatorPolicy(topic_weights=TopicWeights(sports=0.9, entertainment=0.2, current_affairs=0.2, other=0.1))
    c1 = _cand("c1", "WICKET", "sports", "a1")
    c2 = _cand("c2", "MEDAL", "sports", "a1")  # same article -> diversity penalty
    c3 = _cand("c3", "ALBUM", "entertainment", "a2")
    ranked = rank_candidates([c1, c2, c3], policy)
    assert ranked[0].candidate_id == "c1"
    assert ranked[0].quality_score > ranked[1].quality_score
