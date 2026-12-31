from datetime import date, datetime, timezone

from crossword.grid_engine import GridEngine, GridEngineConfig
from schemas.candidates import CandidatePool, CrosswordCandidate


def _make_pool(answers: list[str]) -> CandidatePool:
    cands = [
        CrosswordCandidate(
            candidate_id=f"cand-{i:03d}",
            answer=ans,
            original_form=ans.lower(),
            clue=f"Synthetic clue number {i}",
            topic="sports" if i % 2 == 0 else "entertainment",
            source={
                "article_id": f"art-{i}",
                "title": f"Synthetic article {i}",
                "url": f"https://synthetic.local/art-{i}",
                "published_date": date(2026, 12, 30),
                "source_name": "Synthetic News",
            },
            evidence={"evidence_quote": f"Quote containing {ans.lower()}", "evidence_scope": "full_text"},
            word_length=len(ans),
            quality_score=round(0.9 - i * 0.02, 4),
        )
        for i, ans in enumerate(answers, start=1)
    ]
    return CandidatePool(
        pool_id="pool-synth",
        news_date=date(2026, 12, 30),
        created_at=datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc),
        policy_revision=0,
        candidates=cands,
        total_candidates=len(cands),
        accepted_candidates=len(cands),
        rejected_candidates=0,
    )


def test_known_solvable_8_words_and_determinism() -> None:
    # Exact 8 words from sample_puzzle.json (synthetic fixture)
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    pool = _make_pool(words)
    engine = GridEngine(GridEngineConfig(max_search_nodes=50000, max_solutions=3))

    res1 = engine.build(pool, puzzle_id="synth-1")
    res2 = engine.build(pool, puzzle_id="synth-1")

    assert res1.success is True and res1.solution is not None
    assert res2.success is True and res2.solution is not None
    assert res1.solution.grid == res2.solution.grid
    assert [w.id for w in res1.solution.words] == [w.id for w in res2.solution.words]
    assert res1.solution.validation_summary["valid"] is True


def test_insufficient_1_candidate_pool_rejected() -> None:
    pool = _make_pool(["WICKET"])
    res = GridEngine().build(pool, puzzle_id="synth-fail")
    assert res.success is False
    assert res.failure_category == "insufficient_candidates"


def test_subset_selection_from_12_candidates() -> None:
    words = [
        "ZZZZZZ", "QQQQQQ",  # incompatible high-ranked words
        "TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER",
        "PLANET", "ROCKET",
    ]
    pool = _make_pool(words)
    res = GridEngine(GridEngineConfig(max_search_nodes=200000, max_solutions=1)).build(pool, puzzle_id="synth-12")
    assert res.success is True
    assert res.solution is not None
    assert len(res.solution.words) == 8


def test_full_deterministic_reproducibility_5_runs() -> None:
    words = ["TRAILER", "WICKET", "ALBUM", "BUDGET", "MEDAL", "MERGER", "ACTOR", "SINGER"]
    pool = _make_pool(words)
    engine = GridEngine(GridEngineConfig(max_search_nodes=50000, max_solutions=3))
    runs = [engine.build(pool, puzzle_id="det-5").solution for _ in range(5)]
    assert all(r is not None for r in runs)
    base = runs[0].model_dump()
    for r in runs[1:]:
        assert r.model_dump() == base


def test_backtracking_state_restoration() -> None:
    from crossword.placement import GridState, PlacedWord

    gs = GridState()
    w1 = PlacedWord("c1", "ALBUM", "across", 2, 0)
    w2 = PlacedWord("c2", "TRAILER", "down", 0, 0)
    gs.place_word(w1)
    snap_cells = [row[:] for row in gs.cells]
    snap_refs = [row[:] for row in gs.ref_counts]
    snap_placements = list(gs.placements)

    gs.place_word(w2)
    assert gs.ref_counts[2][0] == 2
    # Simulate failed branch -> backtrack w2
    gs.remove_word(w2)

    assert gs.cells == snap_cells
    assert gs.ref_counts == snap_refs
    assert gs.placements == snap_placements
