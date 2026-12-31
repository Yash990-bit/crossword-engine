from datetime import date, datetime, timezone

import pytest
from pydantic import ValidationError

from schemas.candidates import CandidatePool, CrosswordCandidate


def _make_candidate(**overrides) -> dict:
    base = {
        "candidate_id": "cand-001",
        "answer": "MEDAL",
        "original_form": "medal",
        "clue": "Prize earned by the teenage sprinter",
        "topic": "sports",
        "source": {
            "article_id": "art-1",
            "title": "Teenage sprinter wins first medal",
            "url": "https://example.com/sports/1",
            "published_date": date(2026, 12, 30),
            "source_name": "The Guardian",
        },
        "evidence": {
            "evidence_quote": "A teenage sprinter won her first medal.",
            "evidence_scope": "full_text",
        },
        "word_length": 5,
    }
    base.update(overrides)
    return base


def test_valid_candidate() -> None:
    c = CrosswordCandidate.model_validate(_make_candidate())
    assert c.answer == "MEDAL"
    assert c.word_length == 5


def test_lowercase_answer_rejected() -> None:
    with pytest.raises(ValidationError):
        CrosswordCandidate.model_validate(_make_candidate(answer="medal"))


def test_short_answer_rejected() -> None:
    with pytest.raises(ValidationError):
        CrosswordCandidate.model_validate(_make_candidate(answer="ME", word_length=2))


def test_word_length_mismatch_rejected() -> None:
    with pytest.raises(ValidationError):
        CrosswordCandidate.model_validate(_make_candidate(answer="MEDAL", word_length=6))


def test_clue_answer_leakage_rejected() -> None:
    with pytest.raises(ValidationError):
        CrosswordCandidate.model_validate(_make_candidate(clue="First medal won by sprinter"))


def test_unexpected_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        CrosswordCandidate.model_validate(_make_candidate(extra_field=123))


def test_pool_rejects_duplicate_answers() -> None:
    c1 = CrosswordCandidate.model_validate(_make_candidate(candidate_id="c1", answer="MEDAL"))
    c2 = CrosswordCandidate.model_validate(_make_candidate(candidate_id="c2", answer="MEDAL"))
    with pytest.raises(ValidationError):
        CandidatePool(
            pool_id="pool-1",
            news_date=date(2026, 12, 30),
            created_at=datetime.now(timezone.utc),
            policy_revision=0,
            candidates=[c1, c2],
            total_candidates=2,
            accepted_candidates=2,
            rejected_candidates=0,
        )
