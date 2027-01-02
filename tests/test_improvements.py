from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from agents.content_filter import filter_enjoyable_articles, is_distressing_article
from agents.creator import CreatorAgent
from agents.llm.base import LLMConfig, LLMError
from agents.player_session import play_persona_session
from agents.prompts.answer_extraction import build_extraction_prompt
from crossword.grid_engine import GridEngine, GridEngineConfig
from evaluation.evaluator import evaluate_puzzle
from learning.controller import LearningController
from learning.lesson_extractor import extract_lessons
from news.config import NewsConfig
from news.providers.guardian import BALANCED_SECTIONS, GuardianProvider
from schemas.candidates import CandidatePool, CrosswordCandidate
from schemas.news import NewsArticle, NewsDayBundle
from schemas.policy import CreatorPolicy
from schemas.puzzle import Puzzle


class _SequenceLLM:
    name = "sequence-fake"

    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str]] = []

    def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        if not self._responses:
            raise AssertionError("Unexpected extra LLM call")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _make_article(idx: int, title: str, topic: str, body: str, d: date = date(2026, 12, 30)) -> NewsArticle:
    url = f"https://www.theguardian.com/{topic}/2026/dec/30/story-{idx}"
    return NewsArticle(
        article_id=f"art-{idx}",
        title=title,
        headline=title,
        url=url,
        canonical_url=url,
        source_name="The Guardian",
        published_date=d,
        published_at_raw=f"{d.isoformat()}T10:00:00Z",
        topic=topic,  # type: ignore[arg-type]
        full_text=body,
        full_text_status="extracted",
        retrieved_at=datetime(d.year, d.month, d.day, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        classification_method=f"provider_section:{topic}",
    )


def _make_sample_solution() -> tuple[Puzzle, NewsDayBundle]:
    sample = json.loads(Path("sample_puzzle.json").read_text(encoding="utf-8"))
    puzzle = Puzzle.model_validate(sample)
    articles = [
        _make_article(i, w.source.title, w.topic, f"Report covering {w.answer.lower()} today.", puzzle.news_date)
        for i, w in enumerate(puzzle.words, start=1)
    ]
    bundle = NewsDayBundle(
        news_date=puzzle.news_date,
        collected_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        articles=articles,
        topic_counts={"sports": 2, "entertainment": 3, "current_affairs": 3},
    )
    return puzzle, bundle


def test_player_retries_wrong_word_with_pattern_and_past_guesses() -> None:
    puzzle, bundle = _make_sample_solution()
    cands = [
        CrosswordCandidate(
            candidate_id=f"c-{i}",
            answer=w.answer,
            original_form=w.answer.lower(),
            clue=w.clue,
            topic=w.topic,
            source={
                "article_id": f"art-{i}",
                "title": w.source.title,
                "url": w.source.url,
                "published_date": w.source.published_date,
                "source_name": "The Guardian",
            },
            evidence={"evidence_quote": w.answer.lower(), "evidence_scope": "full_text"},
            word_length=len(w.answer),
            quality_score=0.9 - i * 0.01,
        )
        for i, w in enumerate(puzzle.words, start=1)
    ]
    pool = CandidatePool(
        pool_id="p-retry",
        news_date=puzzle.news_date,
        created_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        policy_revision=0,
        candidates=cands,
        total_candidates=len(cands),
        accepted_candidates=len(cands),
        rejected_candidates=0,
    )
    res = GridEngine(GridEngineConfig(max_search_nodes=100000, max_solutions=1)).build(pool, puzzle_id="retry-test")
    assert res.success and res.solution is not None
    sol = res.solution
    target = sol.words[0]

    wrong_guess = "X" * len(target.answer)
    llm = _SequenceLLM([
        json.dumps({"word_id": target.id, "guess": wrong_guess}),
        json.dumps({"word_id": target.id, "guess": target.answer}),
        json.dumps({"word_id": sol.words[1].id, "guess": "WRONG1"}),
        json.dumps({"word_id": sol.words[2].id, "guess": "WRONG2"}),
        json.dumps({"word_id": sol.words[3].id, "guess": "WRONG3"}),
    ])
    session = play_persona_session(sol, bundle, "sports_fan", llm=llm)
    assert session.words_solved == 1
    assert session.gave_up is True
    assert session.attempts[0].word == target.id and session.attempts[0].guess == wrong_guess
    assert session.attempts[1].word == target.id and session.attempts[1].guess == target.answer

    second_payload = json.loads(llm.calls[1][1])
    assert second_payload["wrong_guesses_by_word"][target.id] == [wrong_guess]
    target_view = next(w for w in second_payload["puzzle_view"]["words"] if w["id"] == target.id)
    assert target_view["pattern"] == "_" * len(target.answer)


def test_player_api_error_propagates_and_never_counts_as_miss() -> None:
    puzzle, bundle = _make_sample_solution()
    cands = [
        CrosswordCandidate(
            candidate_id=f"c-{i}",
            answer=w.answer,
            original_form=w.answer.lower(),
            clue=w.clue,
            topic=w.topic,
            source={
                "article_id": f"art-{i}",
                "title": w.source.title,
                "url": w.source.url,
                "published_date": w.source.published_date,
                "source_name": "The Guardian",
            },
            evidence={"evidence_quote": w.answer.lower(), "evidence_scope": "full_text"},
            word_length=len(w.answer),
            quality_score=0.9 - i * 0.01,
        )
        for i, w in enumerate(puzzle.words, start=1)
    ]
    pool = CandidatePool(
        pool_id="p-err",
        news_date=puzzle.news_date,
        created_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        policy_revision=0,
        candidates=cands,
        total_candidates=len(cands),
        accepted_candidates=len(cands),
        rejected_candidates=0,
    )
    sol = GridEngine(GridEngineConfig(max_search_nodes=100000, max_solutions=1)).build(pool, puzzle_id="err-test").solution
    assert sol is not None

    llm = _SequenceLLM([LLMError("HTTP 429 rate limited")])
    with pytest.raises(LLMError):
        play_persona_session(sol, bundle, "sports_fan", llm=llm)


def test_content_filter_skips_distressing_articles() -> None:
    bad = _make_article(1, "Police investigate fatal stabbing in city centre", "current_affairs", "A fatal stabbing.")
    good = _make_article(2, "Striker scores late winner in derby match", "sports", "Exciting football match.")
    assert is_distressing_article(bad) is True
    assert is_distressing_article(good) is False
    kept = filter_enjoyable_articles([bad, good])
    assert [a.article_id for a in kept] == ["art-2"]


def test_creator_iterative_extraction_and_one_word_per_article() -> None:
    words = ["CRICKET", "CINEMA", "BUDGET", "STRIKER", "CONCERT", "TARIFF", "BOWLER", "TRAILER"]
    articles = [
        _make_article(
            i,
            f"Headline {i}",
            "sports" if i % 3 == 0 else "entertainment" if i % 3 == 1 else "current_affairs",
            f"Today the story covers {words[i - 1].lower()} in detail.",
        )
        for i in range(1, 9)
    ]
    bundle = NewsDayBundle(
        news_date=date(2026, 12, 30),
        collected_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        provider="guardian",
        articles=articles,
        topic_counts={"sports": 2, "entertainment": 3, "current_affairs": 3},
    )

    round1 = json.dumps({
        "candidates": [
            {
                "answer": "CRICKET",
                "original_form": "cricket",
                "clue": "Bat-and-ball sport featured in today's match",
                "article_id": "art-1",
                "evidence_quote": "covers cricket in detail",
                "evidence_scope": "full_text",
                "topic": "entertainment",
                "explanation": "Matches article body.",
            },
            {
                "answer": "TODAY",
                "original_form": "today",
                "clue": "This day",
                "article_id": "art-1",
                "evidence_quote": "Today the story",
                "evidence_scope": "full_text",
                "topic": "entertainment",
                "explanation": "Duplicate article.",
            },
        ]
    })
    round2 = json.dumps({
        "candidates": [
            {
                "answer": "CINEMA",
                "original_form": "cinema",
                "clue": "Film venue highlighted in arts news",
                "article_id": "art-2",
                "evidence_quote": "covers cinema in detail",
                "evidence_scope": "full_text",
                "topic": "current_affairs",
                "explanation": "Matches article body.",
            }
        ]
    })
    llm = _SequenceLLM([round1, round2])
    creator = CreatorAgent(
        llm=llm,
        config=LLMConfig(min_viable_candidates=1),
        max_extraction_rounds=2,
        target_pool_size=20,
    )
    res = creator.generate_candidates(bundle, CreatorPolicy(lessons=["Avoid obscure surnames."]))
    assert res.pool is not None
    answers = {c.answer for c in res.pool.candidates}
    assert answers == {"CRICKET", "CINEMA"}
    assert "Avoid obscure surnames." in llm.calls[0][1]
    assert "CRICKET" in llm.calls[1][1]


def test_lessons_saved_to_policy_and_injected_in_prompt() -> None:
    puzzle, _ = _make_sample_solution()
    evaluation = evaluate_puzzle(puzzle)
    llm = _SequenceLLM([json.dumps({"lessons": ["Avoid obscure surnames from minor stories."]})])
    lessons = extract_lessons(puzzle, evaluation, llm=llm)
    assert lessons == ["Avoid obscure surnames from minor stories."]

    controller = LearningController()
    feedback, updated_policy = controller.compute_update(evaluation, CreatorPolicy(), new_lessons=lessons)
    assert feedback.lessons_learned == lessons
    assert updated_policy.lessons == lessons

    prompt = build_extraction_prompt([], updated_policy)
    assert "Avoid obscure surnames from minor stories." in prompt


def test_guardian_provider_balanced_sections_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GUARDIAN_API_KEY", "dummy-key-for-unit-test")
    provider = GuardianProvider(NewsConfig(api_key_env_var="GUARDIAN_API_KEY"))
    captured_sections: list[str] = []

    def _fake_query(news_date: date, limit: int, api_key: str, section: str | None = None):
        captured_sections.append(section or "")
        return []

    with patch.object(provider, "_fetch_query", side_effect=_fake_query):
        provider.fetch_for_date(date(2026, 12, 30), limit=30)

    assert set(BALANCED_SECTIONS).issubset(set(captured_sections))
