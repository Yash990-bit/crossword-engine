from __future__ import annotations

import json
import shutil
from pathlib import Path

from evaluation.validator import validate_puzzle_file
from learning.improvement_log import ImprovementLogger


def build_submission_package(
    puzzles_dir: Path,
    log_path: Path,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    sub_puzzles = output_dir / "puzzles"
    sub_puzzles.mkdir(parents=True, exist_ok=True)

    final_files = ["final-1.json", "final-2.json", "final-3.json"]
    for fname in final_files:
        src = puzzles_dir / fname
        if not src.is_file():
            raise FileNotFoundError(f"Missing final puzzle: {src}")
        val = validate_puzzle_file(src)
        if not val.is_valid:
            raise ValueError(f"Final puzzle {src} failed validation: {val.errors}")
        if src.resolve() != (sub_puzzles / fname).resolve():
            shutil.copy2(src, sub_puzzles / fname)

    logger = ImprovementLogger(log_path)
    entries = logger.load_entries()
    if len(entries) != 5:
        raise ValueError(f"Expected exactly 5 training log entries, found {len(entries)}")

    shutil.copy2(log_path, output_dir / "improvement_log.jsonl")
    (output_dir / "training_report.md").write_text(logger.render_markdown(), encoding="utf-8")

    manifest = {
        "puzzles": [f"puzzles/{f}" for f in final_files],
        "improvement_log": "improvement_log.jsonl",
        "training_rounds": len(entries),
        "training_report": "training_report.md",
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output_dir
