import json
from datetime import date, datetime, timezone
from pathlib import Path

from agents.llm.base import LLMProvider
from agents.player_cli import main as player_cli_main
from crossword.grid_engine import GridEngine
from evaluation.validator import validate_puzzle_file
from schemas.candidates import CandidatePool, CrosswordCandidate
from schemas.news import NewsArticle, NewsDayBundle


def test_full_puzzle_assembly_and_cli_passes_check_puzzle(tmp_path: Path) -> None:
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
    sol = GridEngine().build(pool, "final-synth-1").solution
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

    gs_path = tmp_path / "gs.json"
    nb_path = tmp_path / "nb.json"
    out_path = tmp_path / "final_puzzle.json"
    gs_path.write_text(sol.model_dump_json(indent=2), encoding="utf-8")
    nb_path.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")

    class _AllEmptyLLM(LLMProvider):
        name = "empty"
        def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
            req = json.loads(user_prompt)
            attempted = set(req["attempted_word_ids"])
            next_w = next(w["id"] for w in req["puzzle_view"]["words"] if w["id"] not in attempted)
            return json.dumps({"word_id": next_w, "guess": ""})

    rc = player_cli_main(
        ["--grid-solution", str(gs_path), "--news-bundle", str(nb_path), "--output", str(out_path)],
        llm_override=_AllEmptyLLM(),
    )
    assert rc == 0
    assert out_path.is_file()

    val = validate_puzzle_file(out_path)
    assert val.is_valid is True
    assert val.checker_passed is True
