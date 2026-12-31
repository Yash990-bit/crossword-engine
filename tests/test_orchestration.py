import json
from datetime import date
from pathlib import Path

import pytest

from agents.llm.base import LLMProvider
from learning.improvement_log import ImprovementLogger
from news.providers.base import NewsProvider, RawNewsItem
from orchestration.config import FinalEvalConfig, TrainingConfig
from orchestration.final_evaluation import run_final_evaluation
from orchestration.preflight import run_preflight
from orchestration.submission_builder import build_submission_package
from orchestration.training_runner import TrainingRunner


class _MockNewsProvider(NewsProvider):
    name = "mock-guardian"

    def fetch_for_date(self, news_date: date, limit: int = 50) -> list[RawNewsItem]:
        d_str = news_date.isoformat()
        words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
        topics = ["entertainment", "sports", "entertainment", "current_affairs", "sports", "current_affairs", "entertainment", "entertainment"]
        return [
            RawNewsItem(
                article_id=f"art-{d_str}-{i}",
                title=f"Story about {w.lower()} on {d_str}",
                headline=f"Story about {w.lower()} on {d_str}",
                url=f"https://theguardian.com/news/{d_str}/{i}",
                source_name="The Guardian",
                published_at_raw=f"{d_str}T10:00:00Z",
                provider="guardian",
                section=t,
                body_text=f"Detailed report mentioning {w.lower()} on {d_str}.",
            )
            for i, (w, t) in enumerate(zip(words, topics), 1)
        ]


class _MockCreatorLLM(LLMProvider):
    name = "mock-gemini-creator"

    def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
        # Extract date from article_id in user_prompt
        import re
        m = re.search(r"art-(\d{4}-\d{2}-\d{2})-1", user_prompt)
        d_str = m.group(1) if m else "2026-12-20"
        words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
        topics = ["entertainment", "sports", "entertainment", "current_affairs", "sports", "current_affairs", "entertainment", "entertainment"]
        return json.dumps({
            "candidates": [
                {
                    "article_id": f"art-{d_str}-{i}",
                    "answer": w,
                    "original_form": w.lower(),
                    "clue": f"News item number {i} from {d_str}",
                    "topic": t,
                    "evidence_quote": f"Detailed report mentioning {w.lower()} on {d_str}.",
                    "evidence_scope": "full_text",
                    "explanation": "Grounded in body.",
                }
                for i, (w, t) in enumerate(zip(words, topics), 1)
            ]
        })


class _MockPlayerLLM(LLMProvider):
    name = "mock-gemini-player"

    def generate_structured(self, system_prompt: str, user_prompt: str) -> str:
        req = json.loads(user_prompt)
        attempted = set(req["attempted_word_ids"])
        next_w = next(w["id"] for w in req["puzzle_view"]["words"] if w["id"] not in attempted)
        return json.dumps({"word_id": next_w, "guess": ""})


def test_date_validation_rules() -> None:
    with pytest.raises(ValueError):
        TrainingConfig(
            run_id="r1",
            training_dates=[date(2026, 12, 20)] * 5,  # duplicates
        )
    with pytest.raises(ValueError):
        FinalEvalConfig(
            run_id="f1",
            submission_date=date(2026, 12, 31),
            final_dates=[date(2026, 12, 26), date(2026, 12, 27), date(2026, 12, 28)],  # missing 2026-12-30
            training_dates=[date(2026, 12, d) for d in (20, 21, 22, 23, 24)],
        )


def test_preflight_blocks_without_guardian_key(monkeypatch) -> None:
    monkeypatch.delenv("GUARDIAN_API_KEY", raising=False)
    pre = run_preflight(production_mode=True)
    assert pre.passed is False
    assert pre.blocked is True
    assert "GUARDIAN_API_KEY" in pre.missing_env_vars


def test_full_5_round_training_final_eval_and_submission(tmp_path: Path) -> None:
    train_dates = [date(2026, 12, d) for d in (20, 21, 22, 23, 24)]
    final_dates = [date(2026, 12, 28), date(2026, 12, 29), date(2026, 12, 30)]
    sub_date = date(2026, 12, 31)

    t_cfg = TrainingConfig(
        run_id="test-5-rounds",
        training_dates=train_dates,
        output_dir=tmp_path / "training",
        policy_path=tmp_path / "creator_policy.json",
        improvement_log_path=tmp_path / "improvement_log.jsonl",
        run_state_path=tmp_path / "run_state.json",
        production_mode=False,
    )

    runner = TrainingRunner(t_cfg, _MockNewsProvider(), _MockCreatorLLM(), _MockPlayerLLM())
    state = runner.run(resume=False)
    assert state.completed_rounds == [1, 2, 3, 4, 5]
    assert state.policy_revisions[5] == 5  # all 0 solved -> too_hard each round -> +1 rev per round

    entries = ImprovementLogger(t_cfg.improvement_log_path).load_entries()
    assert len(entries) == 5

    # Resume is idempotent and does not duplicate rounds
    state2 = runner.run(resume=True)
    assert state2.completed_rounds == [1, 2, 3, 4, 5]
    assert len(ImprovementLogger(t_cfg.improvement_log_path).load_entries()) == 5

    # Final 3-puzzle evaluation with frozen policy
    f_cfg = FinalEvalConfig(
        run_id="test-final",
        submission_date=sub_date,
        final_dates=final_dates,
        training_dates=train_dates,
        output_dir=tmp_path / "final_puzzles",
        policy_path=t_cfg.policy_path,
        production_mode=False,
    )
    puzzles = run_final_evaluation(f_cfg, _MockNewsProvider(), _MockCreatorLLM(), _MockPlayerLLM())
    assert [p.puzzle_id for p in puzzles] == ["final-1", "final-2", "final-3"]

    # Submission packaging
    sub_dir = build_submission_package(
        puzzles_dir=f_cfg.output_dir,
        log_path=t_cfg.improvement_log_path,
        output_dir=tmp_path / "submission",
    )
    assert (sub_dir / "puzzles" / "final-1.json").is_file()
    assert (sub_dir / "puzzles" / "final-2.json").is_file()
    assert (sub_dir / "puzzles" / "final-3.json").is_file()
    assert (sub_dir / "improvement_log.jsonl").is_file()
    assert (sub_dir / "training_report.md").is_file()
    assert (sub_dir / "manifest.json").is_file()
