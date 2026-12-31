from datetime import date, datetime, timezone
from pathlib import Path

from crossword.cli import main as crossword_cli_main
from crossword.grid_engine import GridEngine
from crossword.grid_validator import validate_grid_solution
from schemas.candidates import CandidatePool, CrosswordCandidate


def _make_pool(answers: list[str]) -> CandidatePool:
    cands = [
        CrosswordCandidate(
            candidate_id=f"cand-{i:03d}",
            answer=ans,
            original_form=ans.lower(),
            clue=f"Synthetic clue {i}",
            topic="sports",
            source={
                "article_id": f"art-{i}",
                "title": f"Title {i}",
                "url": f"https://synthetic.local/{i}",
                "published_date": date(2026, 12, 30),
                "source_name": "Synthetic",
            },
            evidence={"evidence_quote": ans.lower(), "evidence_scope": "headline"},
            word_length=len(ans),
            quality_score=0.8,
        )
        for i, ans in enumerate(answers, start=1)
    ]
    return CandidatePool(
        pool_id="pool-cli",
        news_date=date(2026, 12, 30),
        created_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        policy_revision=0,
        candidates=cands,
        total_candidates=len(cands),
        accepted_candidates=len(cands),
        rejected_candidates=0,
    )


def test_grid_validator_detects_accidental_extra_word() -> None:
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    res = GridEngine().build(_make_pool(words), puzzle_id="val-1")
    assert res.success and res.solution is not None

    # Corrupt grid by adding an accidental 2-letter word
    bad_grid = list(res.solution.grid)
    bad_grid[0] = bad_grid[0][:7] + "AB"
    bad_sol = res.solution.model_copy(update={"grid": bad_grid})
    v = validate_grid_solution(bad_sol)
    assert v.valid is False
    assert len(v.errors) >= 1


def test_crossword_cli_build_and_insufficient_error(tmp_path: Path) -> None:
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    pool_path = tmp_path / "pool.json"
    pool_path.write_text(_make_pool(words).model_dump_json(indent=2), encoding="utf-8")

    out_path = tmp_path / "out" / "training-1.json"
    rc = crossword_cli_main([
        "build",
        "--candidate-pool", str(pool_path),
        "--puzzle-id", "training-1",
        "--output", str(out_path),
    ])
    assert rc == 0
    assert out_path.is_file()

    # Insufficient 1-candidate pool
    small_path = tmp_path / "small.json"
    small_path.write_text(_make_pool(["WICKET"]).model_dump_json(indent=2), encoding="utf-8")
    rc_fail = crossword_cli_main([
        "build",
        "--candidate-pool", str(small_path),
        "--puzzle-id", "training-fail",
        "--dry-run",
    ])
    assert rc_fail == 1
