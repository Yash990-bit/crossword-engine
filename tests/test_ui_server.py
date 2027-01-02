from ui.server import _build_puzzle_catalog, load_overview


def test_ui_overview_loads_puzzles_policy_and_log() -> None:
    ov = load_overview()
    ids = {p["id"] for p in ov["puzzles"]}
    assert {"final-1", "final-2", "final-3", "sample"}.issubset(ids)
    assert ov["policy"] is not None
    assert len(ov["improvement_log"]) == 5


def test_ui_catalog_only_contains_existing_files() -> None:
    cat = _build_puzzle_catalog()
    assert cat
    for _, path in cat.values():
        assert path.exists()
