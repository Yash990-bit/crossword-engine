import json
from datetime import date, datetime, timezone

import pytest

from agents.llm.base import LLMProvider
from agents.player_session import play_persona_session
from crossword.grid_engine import GridEngine
from schemas.candidates import CandidatePool, CrosswordCandidate
from schemas.news import NewsArticle, NewsDayBundle


def _setup_solution_and_bundle():
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    cands = [
        CrosswordCandidate(
            candidate_id=f"c{i}", answer=w, original_form=w.lower(), clue=f"Clue {i}",
            topic="sports", source={"article_id": "art-1", "title": "T", "url": "https://synth.local/1", "published_date": date(2026,12,30), "source_name": "Synth"},
            evidence={"evidence_quote": w.lower(), "evidence_scope": "headline"}, word_length=len(w), quality_score=0.8,
        )
        for i, w in enumerate(words, 1)
    ]
    pool = CandidatePool(pool_id="p", news_date=date(2026,12,30), created_at=datetime.now(timezone.utc), policy_revision=0, candidates=cands, total_candidates=8, accepted_candidates=8, rejected_candidates=0)
    sol = GridEngine().build(pool, "sess-1").solution
    assert sol is not None
    bundle = NewsDayBundle(
        news_date=date(2026, 12, 30),
        collected_at=datetime.now(timezone.utc),
        provider="guardian",
        articles=[
            NewsArticle(
                article_id="art-1", title="H", headline="H", url="https://synth.local/1",
                canonical_url="https://synth.local/1", source_name="Synth",
                published_date=date(2026, 12, 30), published_at_raw="2026-12-30T10:00:00Z",
                topic="sports", full_text="Body", full_text_status="extracted",
                retrieved_at=datetime.now(timezone.utc), provider="guardian", classification_method="test",
            )
        ],
    )
    return sol, bundle


@pytest.mark.parametrize("persona_id,limit", [("sports_fan", 3), ("entertainment_fan", 4), ("current_affairs_fan", 6)])
def test_exact_miss_limits_and_streak_reset(persona_id: str, limit: int) -> None:
    sol, bundle = _setup_solution_and_bundle()
    wids = [w.id for w in sol.words]
    ans0 = sol.words[0].answer

    # Sequence: (limit - 1) misses, then 1 correct (resets streak), then `limit` misses -> gave_up=True
    scripted = [(wids[i], "WRONG") for i in range(limit - 1)]
    scripted.append((wids[0] if limit - 1 > 0 else wids[0], ans0))  # wait: use unique word_ids!
    # Build with unique word_ids:
    scripted = []
    idx = 0
    for _ in range(limit - 1):
        scripted.append((wids[idx], "WRONG"))
        idx += 1
    # Correct guess on wids[idx]
    correct_ans = next(w.answer for w in sol.words if w.id == wids[idx])
    scripted.append((wids[idx], correct_ans.lower()))  # test lowercase normalization too
    idx += 1
    # Now `limit` consecutive misses (or until all 8 words exhausted)
    while idx < len(wids) and len(scripted) < (limit - 1) + 1 + limit:
        scripted.append((wids[idx], ""))
        idx += 1

    class _ScriptedLLM(LLMProvider):
        name = "scripted"
        def __init__(self):
            self.i = 0
        def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
            wid, g = scripted[self.i]
            self.i += 1
            return json.dumps({"word_id": wid, "guess": g})

    res = play_persona_session(sol, bundle, persona_id, _ScriptedLLM())  # type: ignore[arg-type]
    assert res.words_solved == 1
    if len(scripted) == (limit - 1) + 1 + limit:
        assert res.gave_up is True
        assert res.final_consecutive_misses == limit


def test_correct_guess_reveals_only_that_personas_grid() -> None:
    sol, bundle = _setup_solution_and_bundle()
    wicket_word = next(w for w in sol.words if w.answer == "WICKET")
    other_words = [w.id for w in sol.words if w.id != wicket_word.id]

    grids_seen: dict[str, list[list[str]]] = {"sports_fan": [], "entertainment_fan": [], "current_affairs_fan": []}

    class _PerPersonaLLM(LLMProvider):
        name = "per-persona"
        def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
            req = json.loads(user_prompt)
            persona = req["persona"]
            grids_seen[persona].append(req["puzzle_view"]["grid"])
            turn = req["turn_number"]
            if persona == "sports_fan" and turn == 1:
                return json.dumps({"word_id": wicket_word.id, "guess": "WICKET"})
            attempted = set(req["attempted_word_ids"])
            next_w = next(wid for wid in other_words if wid not in attempted)
            return json.dumps({"word_id": next_w, "guess": ""})

    llm = _PerPersonaLLM()
    play_persona_session(sol, bundle, "sports_fan", llm)
    play_persona_session(sol, bundle, "entertainment_fan", llm)
    play_persona_session(sol, bundle, "current_affairs_fan", llm)

    # sports_fan turn 2 grid has WICKET revealed
    sp_turn2 = "".join(grids_seen["sports_fan"][1])
    assert "W" in sp_turn2 and "K" in sp_turn2

    # entertainment_fan and current_affairs_fan grids remain completely masked ('#' and '_' only)
    for other in ("entertainment_fan", "current_affairs_fan"):
        for grid in grids_seen[other]:
            assert all(ch in ("#", "_") for row in grid for ch in row)
