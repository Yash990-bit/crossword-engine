from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class PreflightResult:
    passed: bool
    blocked: bool = False
    missing_env_vars: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def run_preflight(production_mode: bool = True) -> PreflightResult:
    errors: list[str] = []
    missing_env: list[str] = []

    for ref in ("check_puzzle.py", "sample_puzzle.json"):
        if not Path(ref).is_file():
            errors.append(f"Missing reference file: {ref}")

    if production_mode:
        for var in ("GUARDIAN_API_KEY", "GEMINI_API_KEY"):
            if not os.environ.get(var):
                missing_env.append(var)

    blocked = len(missing_env) > 0
    passed = len(errors) == 0 and not blocked
    return PreflightResult(
        passed=passed,
        blocked=blocked,
        missing_env_vars=missing_env,
        errors=errors,
    )
