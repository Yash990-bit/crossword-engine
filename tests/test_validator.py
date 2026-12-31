import copy
import json
from pathlib import Path

from evaluation.validator import validate_puzzle_file

ROOT = Path(__file__).resolve().parent.parent
SAMPLE_PATH = ROOT / "sample_puzzle.json"
CHECKER_PATH = ROOT / "check_puzzle.py"


def test_sample_passes_pydantic_and_original_validator() -> None:
    res = validate_puzzle_file(SAMPLE_PATH, CHECKER_PATH)
    assert res.schema_passed is True
    assert res.checker_executed is True
    assert res.checker_passed is True
    assert res.is_valid is True
    assert res.exit_code == 0
    assert "PASS" in res.stdout
    assert res.errors == []


def test_invalid_puzzle_fails_schema_and_checker(tmp_path: Path) -> None:
    data = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
    bad = copy.deepcopy(data)
    bad["puzzle_id"] = ""
    bad_path = tmp_path / "bad_puzzle.json"
    bad_path.write_text(json.dumps(bad), encoding="utf-8")

    res = validate_puzzle_file(bad_path, CHECKER_PATH)
    assert res.schema_passed is False
    assert res.checker_executed is True
    assert res.checker_passed is False
    assert res.is_valid is False
    assert res.exit_code == 1
    assert len(res.errors) >= 1


def test_missing_checker_reported(tmp_path: Path) -> None:
    res = validate_puzzle_file(SAMPLE_PATH, tmp_path / "missing_checker.py")
    assert res.schema_passed is True
    assert res.checker_executed is False
    assert res.checker_passed is False
    assert res.is_valid is False
    assert any("Checker script not found" in e for e in res.errors)


def test_missing_json_file_reported(tmp_path: Path) -> None:
    res = validate_puzzle_file(tmp_path / "does_not_exist.json", CHECKER_PATH)
    assert res.schema_passed is False
    assert res.checker_executed is False
    assert res.is_valid is False
    assert any("Puzzle file not found" in e for e in res.errors)


def test_malformed_json_reported(tmp_path: Path) -> None:
    bad_json = tmp_path / "malformed.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    res = validate_puzzle_file(bad_json, CHECKER_PATH)
    assert res.schema_passed is False
    assert res.checker_executed is False
    assert res.is_valid is False
    assert any("Malformed JSON" in e for e in res.errors)


def test_invalid_utf8_json_reported(tmp_path: Path) -> None:
    bad_utf8 = tmp_path / "bad_utf8.json"
    bad_utf8.write_bytes(b"\xff\xfe\x00\x01")
    res = validate_puzzle_file(bad_utf8, CHECKER_PATH)
    assert res.schema_passed is False
    assert res.checker_executed is False
    assert res.is_valid is False
    assert any("Invalid UTF-8 encoding" in e for e in res.errors)


def test_os_error_reported(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "unreadable.json"
    target.write_text("{}", encoding="utf-8")

    def raise_perm(*args, **kwargs):
        raise PermissionError("permission denied")

    monkeypatch.setattr(Path, "read_text", raise_perm)
    res = validate_puzzle_file(target, CHECKER_PATH)
    assert res.schema_passed is False
    assert res.checker_executed is False
    assert res.is_valid is False
    assert any("Failed to read file" in e for e in res.errors)
