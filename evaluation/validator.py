from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from schemas.puzzle import Puzzle

DEFAULT_CHECKER_PATH = Path(__file__).resolve().parent.parent / "check_puzzle.py"


@dataclass
class ValidationResult:
    schema_passed: bool
    checker_executed: bool
    checker_passed: bool
    puzzle: Puzzle | None = None
    errors: list[str] = field(default_factory=list)
    stdout: str = ""
    stderr: str = ""
    exit_code: int | None = None

    @property
    def is_valid(self) -> bool:
        return self.schema_passed and self.checker_executed and self.checker_passed


def validate_puzzle_dict(data: dict) -> tuple[Puzzle | None, list[str]]:
    try:
        puzzle = Puzzle.model_validate(data)
        return puzzle, []
    except ValidationError as exc:
        errors = [
            f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        ]
        return None, errors


def validate_puzzle_file(
    puzzle_path: str | Path,
    checker_path: str | Path | None = None,
) -> ValidationResult:
    p_path = Path(puzzle_path)
    c_path = Path(checker_path) if checker_path is not None else DEFAULT_CHECKER_PATH

    if not p_path.is_file():
        return ValidationResult(
            schema_passed=False,
            checker_executed=False,
            checker_passed=False,
            errors=[f"Puzzle file not found: {p_path}"],
        )

    try:
        raw_text = p_path.read_text(encoding="utf-8")
        data = json.loads(raw_text)
    except OSError as exc:
        return ValidationResult(
            schema_passed=False,
            checker_executed=False,
            checker_passed=False,
            errors=[f"Failed to read file: {exc}"],
        )
    except UnicodeDecodeError as exc:
        return ValidationResult(
            schema_passed=False,
            checker_executed=False,
            checker_passed=False,
            errors=[f"Invalid UTF-8 encoding: {exc}"],
        )
    except json.JSONDecodeError as exc:
        return ValidationResult(
            schema_passed=False,
            checker_executed=False,
            checker_passed=False,
            errors=[f"Malformed JSON: {exc}"],
        )

    puzzle, schema_errors = validate_puzzle_dict(data)
    schema_passed = puzzle is not None

    if not c_path.is_file():
        return ValidationResult(
            schema_passed=schema_passed,
            checker_executed=False,
            checker_passed=False,
            puzzle=puzzle,
            errors=schema_errors + [f"Checker script not found: {c_path}"],
        )

    try:
        proc = subprocess.run(
            [sys.executable, str(c_path), str(p_path)],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return ValidationResult(
            schema_passed=schema_passed,
            checker_executed=False,
            checker_passed=False,
            puzzle=puzzle,
            errors=schema_errors + [f"Failed to execute checker: {exc}"],
        )

    checker_passed = proc.returncode == 0
    errors = list(schema_errors)
    if not checker_passed:
        checker_msg = proc.stdout.strip() or proc.stderr.strip() or f"Checker exited with {proc.returncode}"
        errors.append(checker_msg)

    return ValidationResult(
        schema_passed=schema_passed,
        checker_executed=True,
        checker_passed=checker_passed,
        puzzle=puzzle,
        errors=errors,
        stdout=proc.stdout,
        stderr=proc.stderr,
        exit_code=proc.returncode,
    )
