from __future__ import annotations

import json
import shutil
from pathlib import Path

from ui.server import UI_DIR, _build_puzzle_catalog, _read_json, load_overview


def build_static_site(out_dir: Path | None = None) -> Path:
    """Export the Crossword Engine UI and JSON snapshots as a static site."""
    target = out_dir or (UI_DIR / "dist")
    if target.exists():
        shutil.rmtree(target)
    (target / "api" / "puzzle").mkdir(parents=True, exist_ok=True)

    for asset in ("index.html", "styles.css", "app.js"):
        shutil.copy2(UI_DIR / asset, target / asset)

    overview = load_overview()
    (target / "api" / "overview.json").write_text(
        json.dumps(overview, indent=2), encoding="utf-8"
    )

    for pid, (_, path) in _build_puzzle_catalog().items():
        data = _read_json(path)
        (target / "api" / "puzzle" / f"{pid}.json").write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    return target


if __name__ == "__main__":
    out = build_static_site()
    print(f"Static UI exported to {out}")
