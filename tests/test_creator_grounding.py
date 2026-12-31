from datetime import date, datetime, timezone

from agents.grounding import verify_candidate_grounding
from schemas.news import NewsArticle


def _sample_article() -> NewsArticle:
    return NewsArticle(
        article_id="art-1",
        title="Teenage sprinter wins first medal",
        headline="Teenage sprinter wins first medal",
        url="https://example.com/sports/1",
        canonical_url="https://example.com/sports/1",
        source_name="The Guardian",
        published_date=date(2026, 12, 30),
        published_at_raw="2026-12-30T10:00:00Z",
        topic="sports",
        full_text="A teenage sprinter won her first   medal at the national championships.",
        full_text_status="extracted",
        retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        classification_method="provider_section:sport",
    )


def test_whitespace_normalized_evidence_passes() -> None:
    res = verify_candidate_grounding(
        answer="MEDAL",
        original_form="medal",
        clue="Prize won at the national championships",
        evidence_quote="A teenage sprinter won her first medal",
        evidence_scope="full_text",
        article=_sample_article(),
    )
    assert res.grounded is True


def test_fabricated_evidence_rejected() -> None:
    res = verify_candidate_grounding(
        answer="GOLD",
        original_form="gold",
        clue="Top prize won at the event",
        evidence_quote="She won a gold trophy",
        evidence_scope="full_text",
        article=_sample_article(),
    )
    assert res.grounded is False
    assert "evidence_quote_not_found_in_source" in res.reasons


def test_answer_not_in_evidence_rejected() -> None:
    res = verify_candidate_grounding(
        answer="CHAMPION",
        original_form="champion",
        clue="Title earned by the sprinter",
        evidence_quote="A teenage sprinter won her first medal",
        evidence_scope="full_text",
        article=_sample_article(),
    )
    assert res.grounded is False
    assert "answer_not_supported_by_evidence" in res.reasons


def test_missing_article_rejected() -> None:
    res = verify_candidate_grounding(
        answer="MEDAL",
        original_form="medal",
        clue="Prize won",
        evidence_quote="medal",
        evidence_scope="headline",
        article=None,
    )
    assert res.grounded is False
    assert "source_article_not_in_bundle" in res.reasons
