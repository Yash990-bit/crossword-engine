from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from ui.server import UI_DIR, _build_puzzle_catalog, _read_json, _read_jsonl, load_overview

ALL_IDS = [
    "final-1",
    "final-2",
    "final-3",
    "training-1",
    "training-2",
    "training-3",
    "training-4",
    "training-5",
    "sample",
]
REQUIRED_PERSONAS = {"sports_fan", "entertainment_fan", "current_affairs_fan"}
MISS_LIMITS = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}


# --- 1-9: Catalog & overview presence for all 9 puzzles ---
@pytest.mark.parametrize("pid", ALL_IDS)
def test_catalog_contains_puzzle(pid: str) -> None:
    cat = _build_puzzle_catalog()
    assert pid in cat
    group, path = cat[pid]
    assert group in {"Final (Unseen)", "Training", "Sample Fixture"}
    assert path.exists()


# --- 10-18: Valid 9x9 grid shape and charset for all 9 puzzles ---
@pytest.mark.parametrize("pid", ALL_IDS)
def test_puzzle_grid_is_9x9_valid_chars(pid: str) -> None:
    data = _read_json(_build_puzzle_catalog()[pid][1])
    grid = data["grid"]
    assert len(grid) == 9
    for row in grid:
        assert len(row) == 9
        assert re.fullmatch(r"[A-Z#]{9}", row)


# --- 19-27: Exactly 8 words matching grid placement & clues for all 9 puzzles ---
@pytest.mark.parametrize("pid", ALL_IDS)
def test_puzzle_words_match_grid_and_have_clues(pid: str) -> None:
    data = _read_json(_build_puzzle_catalog()[pid][1])
    words = data["words"]
    assert len(words) == 8
    grid = data["grid"]
    for w in words:
        ans = w["answer"]
        dr = 1 if w["direction"] == "down" else 0
        dc = 1 if w["direction"] == "across" else 0
        extracted = "".join(
            grid[w["row"] - 1 + dr * i][w["col"] - 1 + dc * i] for i in range(len(ans))
        )
        assert extracted == ans
        assert w["clue"].strip()


# --- 28-36: Persona replay contracts & miss limits for all 9 puzzles ---
@pytest.mark.parametrize("pid", ALL_IDS)
def test_puzzle_plays_valid_for_replay(pid: str) -> None:
    data = _read_json(_build_puzzle_catalog()[pid][1])
    word_map = {w["id"]: w["answer"] for w in data["words"]}
    plays = data["plays"]
    assert {p["persona"] for p in plays} == REQUIRED_PERSONAS
    for pl in plays:
        limit = MISS_LIMITS[pl["persona"]]
        streak = 0
        solved = set()
        for att in pl["attempts"]:
            assert att["word"] in word_map
            if att["guess"] == word_map[att["word"]]:
                streak = 0
                solved.add(att["word"])
            else:
                streak += 1
        assert pl["words_solved"] == len(solved)
        assert pl["gave_up"] == (streak >= limit)


# --- 37-39: Final puzzles strictly use real Guardian URLs matching news_date ---
@pytest.mark.parametrize("pid", ["final-1", "final-2", "final-3"])
def test_final_puzzle_sources_are_real_guardian_urls(pid: str) -> None:
    data = _read_json(_build_puzzle_catalog()[pid][1])
    news_date = data["news_date"]
    for w in data["words"]:
        url = w["source"]["url"]
        assert url.startswith("https://www.theguardian.com/")
        assert w["source"]["published_date"] == news_date


# --- 40-44: Overview, policy & improvement log integrity ---
def test_overview_lists_all_9_puzzles() -> None:
    ov = load_overview()
    assert len(ov["puzzles"]) == 9


def test_overview_policy_has_expected_structure() -> None:
    pol = load_overview()["policy"]
    assert pol is not None
    assert pol["metadata"]["revision"] >= 5
    for k in ("word_familiarity", "clue_directness", "clue_specificity"):
        assert 0.0 <= pol["difficulty"][k] <= 1.0


def test_overview_policy_has_lessons() -> None:
    pol = load_overview()["policy"]
    assert isinstance(pol["lessons"], list)
    assert 1 <= len(pol["lessons"]) <= 6


def test_improvement_log_has_5_rounds() -> None:
    logs = load_overview()["improvement_log"]
    assert len(logs) == 5
    dates = [e["news_date"] for e in logs]
    assert len(set(dates)) == 5


def test_read_jsonl_missing_file_returns_empty(tmp_path: Path) -> None:
    assert _read_jsonl(tmp_path / "does_not_exist.jsonl") == []


# --- 45-50: Static UI assets, XSS safety & accessibility checks ---
def test_ui_assets_exist_and_nonempty() -> None:
    for name in ("index.html", "styles.css", "app.js", "server.py"):
        p = UI_DIR / name
        assert p.exists()
        assert p.stat().st_size > 100


def test_index_html_has_three_tabs_and_panels() -> None:
    html = (UI_DIR / "index.html").read_text(encoding="utf-8")
    for view in ("play", "replay", "learning"):
        assert f'data-view="{view}"' in html
        assert f'id="view-{view}"' in html


def test_index_html_has_aria_and_controls() -> None:
    html = (UI_DIR / "index.html").read_text(encoding="utf-8")
    assert 'role="tablist"' in html
    assert 'role="grid"' in html
    assert 'aria-live="polite"' in html
    for btn_id in ("btn-check", "btn-reveal-word", "btn-reveal-all", "btn-reset"):
        assert f'id="{btn_id}"' in html


def test_app_js_avoids_innerhtml_for_xss_safety() -> None:
    js = (UI_DIR / "app.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js


def test_styles_css_supports_reduced_motion_and_responsive() -> None:
    css = (UI_DIR / "styles.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in css
    assert "@media (max-width:" in css


def test_overview_is_json_serializable() -> None:
    payload = json.dumps(load_overview())
    roundtrip = json.loads(payload)
    assert len(roundtrip["puzzles"]) == 9
