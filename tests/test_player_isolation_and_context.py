import json
from datetime import date, datetime, timezone

import pytest

from agents.llm.base import LLMProvider
from agents.persona_context import build_persona_news_context
from agents.personas import PERSONAS
from agents.player_session import play_persona_session
from agents.player_view import build_player_view
from crossword.grid_engine import GridEngine
from schemas.candidates import CandidatePool, CrosswordCandidate
from schemas.news import NewsArticle, NewsDayBundle


def _synthetic_bundle() -> NewsDayBundle:
    articles = [
        NewsArticle(
            article_id="art-sp", title="Sports Headline", headline="Sports Headline",
            url="https://synth.local/sp", canonical_url="https://synth.local/sp",
            source_name="Synth", published_date=date(2026, 12, 30),
            published_at_raw="2026-12-30T10:00:00Z", topic="sports",
            full_text="SECRET_SPORTS_FULL_TEXT", full_text_status="extracted",
            retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            provider="guardian", classification_method="provider_section:sport",
        ),
        NewsArticle(
            article_id="art-ent", title="Ent Headline", headline="Ent Headline",
            url="https://synth.local/ent", canonical_url="https://synth.local/ent",
            source_name="Synth", published_date=date(2026, 12, 30),
            published_at_raw="2026-12-30T10:00:00Z", topic="entertainment",
            full_text="SECRET_ENT_FULL_TEXT", full_text_status="extracted",
            retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            provider="guardian", classification_method="provider_section:film",
        ),
        NewsArticle(
            article_id="art-ca", title="CA Headline", headline="CA Headline",
            url="https://synth.local/ca", canonical_url="https://synth.local/ca",
            source_name="Synth", published_date=date(2026, 12, 30),
            published_at_raw="2026-12-30T10:00:00Z", topic="current_affairs",
            full_text="SECRET_CA_FULL_TEXT", full_text_status="extracted",
            retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            provider="guardian", classification_method="provider_section:politics",
        ),
        NewsArticle(
            article_id="art-oth", title="Other Headline", headline="Other Headline",
            url="https://synth.local/oth", canonical_url="https://synth.local/oth",
            source_name="Synth", published_date=date(2026, 12, 30),
            published_at_raw="2026-12-30T10:00:00Z", topic="other",
            full_text="SECRET_OTHER_FULL_TEXT", full_text_status="extracted",
            retrieved_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
            provider="guardian", classification_method="keyword_ambiguous_fallback",
        ),
    ]
    return NewsDayBundle(
        news_date=date(2026, 12, 30),
        collected_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        articles=articles,
        topic_counts={"sports": 1, "entertainment": 1, "current_affairs": 1, "other": 1},
    )


def test_persona_configs_are_immutable() -> None:
    p = PERSONAS["sports_fan"]
    assert p.miss_limit == 3
    with pytest.raises(Exception):
        p.miss_limit = 10  # type: ignore[misc]


def test_persona_news_access_matrix() -> None:
    bundle = _synthetic_bundle()

    sp_ctx = build_persona_news_context(bundle, PERSONAS["sports_fan"])
    sp_map = {a.article_id: a.full_text for a in sp_ctx.articles}
    assert sp_map["art-sp"] == "SECRET_SPORTS_FULL_TEXT"
    assert sp_map["art-ent"] is None
    assert sp_map["art-ca"] is None
    assert sp_map["art-oth"] is None

    ent_ctx = build_persona_news_context(bundle, PERSONAS["entertainment_fan"])
    ent_map = {a.article_id: a.full_text for a in ent_ctx.articles}
    assert ent_map["art-ent"] == "SECRET_ENT_FULL_TEXT"
    assert ent_map["art-sp"] is None

    ca_ctx = build_persona_news_context(bundle, PERSONAS["current_affairs_fan"])
    ca_map = {a.article_id: a.full_text for a in ca_ctx.articles}
    assert ca_map["art-ca"] == "SECRET_CA_FULL_TEXT"
    assert ca_map["art-sp"] is None


def test_answer_key_isolated_from_llm_request() -> None:
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    cands = [
        CrosswordCandidate(
            candidate_id=f"c{i}", answer=w, original_form=w.lower(), clue=f"Clue {i}",
            topic="sports", source={"article_id": "art-sp", "title": "T", "url": "https://synth.local/1", "published_date": date(2026,12,30), "source_name": "Synth"},
            evidence={"evidence_quote": w.lower(), "evidence_scope": "headline"}, word_length=len(w), quality_score=0.8,
        )
        for i, w in enumerate(words, 1)
    ]
    pool = CandidatePool(pool_id="p", news_date=date(2026,12,30), created_at=datetime.now(timezone.utc), policy_revision=0, candidates=cands, total_candidates=8, accepted_candidates=8, rejected_candidates=0)
    sol = GridEngine().build(pool, "iso-1").solution
    assert sol is not None

    pv = build_player_view(sol)
    for row in pv.grid:
        assert all(ch in ("#", "_") for ch in row)

    captured_prompts: list[str] = []

    class _SpyLLM(LLMProvider):
        name = "spy"
        def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
            captured_prompts.append(user_prompt)
            wid = sol.words[len(captured_prompts) - 1].id
            return json.dumps({"word_id": wid, "guess": ""})

    play_persona_session(sol, _synthetic_bundle(), "sports_fan", _SpyLLM())
    assert len(captured_prompts) == 3  # gave up after 3 empty guesses
    for prompt in captured_prompts:
        for w in words:
            assert w not in prompt
        assert "SECRET_ENT_FULL_TEXT" not in prompt
        assert "SECRET_CA_FULL_TEXT" not in prompt
