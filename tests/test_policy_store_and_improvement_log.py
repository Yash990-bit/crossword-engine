from pathlib import Path

from learning.cli import main as learning_cli_main
from learning.improvement_log import ImprovementLogger
from learning.policy_store import PolicyStore
from schemas.policy import CreatorPolicy

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "sample_puzzle.json"


def test_policy_store_save_and_reload(tmp_path: Path) -> None:
    p_path = tmp_path / "creator_policy.json"
    store = PolicyStore(p_path)
    pol = CreatorPolicy()
    store.save(pol)
    loaded = store.load()
    assert loaded == pol


def test_learning_cli_dry_run_and_commit_and_duplicate_guard(tmp_path: Path) -> None:
    p_path = tmp_path / "creator_policy.json"
    l_path = tmp_path / "improvement_log.jsonl"

    # Dry run does not write files
    rc_dry = learning_cli_main([
        "evaluate", "--puzzle", str(SAMPLE_PATH),
        "--policy-path", str(p_path),
        "--log-path", str(l_path),
        "--dry-run",
    ])
    assert rc_dry == 0
    assert not l_path.exists()

    # Real run commits log entry
    rc = learning_cli_main([
        "evaluate", "--puzzle", str(SAMPLE_PATH),
        "--policy-path", str(p_path),
        "--log-path", str(l_path),
    ])
    assert rc == 0
    assert l_path.is_file()
    md = ImprovementLogger(l_path).render_markdown()
    assert "eval-final-1" in md

    # Duplicate evaluation_id rejected
    rc_dup = learning_cli_main([
        "evaluate", "--puzzle", str(SAMPLE_PATH),
        "--policy-path", str(p_path),
        "--log-path", str(l_path),
    ])
    assert rc_dup == 1


def test_failed_policy_write_preserves_previous_policy(tmp_path: Path, monkeypatch) -> None:
    p_path = tmp_path / "creator_policy.json"
    store = PolicyStore(p_path)
    initial = CreatorPolicy()
    store.save(initial)

    def fail_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr("learning.policy_store.os.replace", fail_replace)
    updated = initial.model_copy(update={"metadata": initial.metadata.model_copy(update={"revision": 9})})
    try:
        store.save(updated)
    except OSError:
        pass

    assert store.load().metadata.revision == 0


def test_updated_policy_consumed_by_next_creator_run(tmp_path: Path) -> None:
    import json
    from datetime import date, datetime, timezone
    from agents.creator import CreatorAgent
    from agents.llm.base import LLMConfig, LLMProvider
    from evaluation.evaluator import evaluate_puzzle
    from learning.controller import LearningController
    from schemas.news import NewsArticle, NewsDayBundle
    from tests.test_learning_controller import _make_puzzle_with_scores

    p_path = tmp_path / "creator_policy.json"
    store = PolicyStore(p_path)
    pol0 = store.load()

    # Evaluate a too-hard puzzle -> update -> persist
    ev = evaluate_puzzle(_make_puzzle_with_scores(2, 3, 4))
    fb, pol1 = LearningController().compute_update(ev, pol0)
    assert fb.update_justified is True
    store.save(pol1)

    # Fresh Creator run loads persisted policy and consumes new revision & difficulty
    reloaded = store.load()
    assert reloaded.metadata.revision == 1

    class _FakeLLM(LLMProvider):
        name = "fake"
        def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
            return json.dumps({"candidates": [{
                "article_id": "a1", "answer": "WICKET", "original_form": "wicket",
                "clue": "Final-ball dismissal", "topic": "sports",
                "evidence_quote": "A dramatic wicket.", "evidence_scope": "full_text", "explanation": "Direct"
            }]})

    bundle = NewsDayBundle(
        news_date=date(2026, 12, 30),
        collected_at=datetime.now(timezone.utc),
        provider="guardian",
        articles=[NewsArticle(
            article_id="a1", title="Wicket", headline="Wicket", url="https://synth.local/1",
            canonical_url="https://synth.local/1", source_name="Synth",
            published_date=date(2026, 12, 30), published_at_raw="2026-12-30T10:00:00Z",
            topic="sports", full_text="A dramatic wicket.", full_text_status="extracted",
            retrieved_at=datetime.now(timezone.utc), provider="guardian", classification_method="test",
        )],
    )
    res = CreatorAgent(_FakeLLM(), LLMConfig(min_viable_candidates=1)).generate_candidates(bundle, reloaded)
    assert res.pool is not None
    assert res.pool.policy_revision == 1
    assert res.pool.candidates[0].word_familiarity == reloaded.difficulty.word_familiarity
