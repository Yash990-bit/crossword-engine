from __future__ import annotations

import argparse
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).resolve().parent.parent
UI_DIR = Path(__file__).resolve().parent


def _build_puzzle_catalog() -> dict[str, tuple[str, Path]]:
    catalog: dict[str, tuple[str, Path]] = {}
    for i in range(1, 4):
        p = ROOT_DIR / "submission" / "puzzles" / f"final-{i}.json"
        if p.exists():
            catalog[f"final-{i}"] = ("Final (Unseen)", p)
    for i in range(1, 6):
        p = ROOT_DIR / "data" / "training" / f"training-{i}.json"
        if p.exists():
            catalog[f"training-{i}"] = ("Training", p)
    sample = ROOT_DIR / "sample_puzzle.json"
    if sample.exists():
        catalog["sample"] = ("Sample Fixture", sample)
    return catalog


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        clean = line.strip()
        if clean:
            rows.append(json.loads(clean))
    return rows


def load_overview() -> dict[str, Any]:
    catalog = _build_puzzle_catalog()
    puzzles: list[dict[str, Any]] = []
    for pid, (group, path) in catalog.items():
        try:
            data = _read_json(path)
            scores = {pl["persona"]: pl["words_solved"] for pl in data.get("plays", [])}
            puzzles.append(
                {
                    "id": pid,
                    "group": group,
                    "puzzle_id": data.get("puzzle_id", pid),
                    "news_date": data.get("news_date", ""),
                    "scores": scores,
                }
            )
        except Exception:
            continue

    policy_path = ROOT_DIR / "policies" / "creator_policy.json"
    policy = _read_json(policy_path) if policy_path.exists() else None
    improvement_log = _read_jsonl(ROOT_DIR / "logs" / "improvement_log.jsonl")
    return {
        "puzzles": puzzles,
        "policy": policy,
        "improvement_log": improvement_log,
    }


class CrosswordUIHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(UI_DIR), **kwargs)

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api/overview":
            self._send_json(load_overview())
            return

        if parsed.path.startswith("/api/puzzle/"):
            pid = parsed.path.removeprefix("/api/puzzle/").strip("/")
            catalog = _build_puzzle_catalog()
            entry = catalog.get(pid)
            if not entry:
                self._send_json({"error": f"Unknown puzzle id: {pid}"}, status=404)
                return
            self._send_json(_read_json(entry[1]))
            return

        if parsed.path in ("/", ""):
            self.path = "/index.html"
        super().do_GET()

    def log_message(self, format: str, *args: Any) -> None:
        # Keep console output crisp for live demos.
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the local Crossword Engine web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), CrosswordUIHandler)
    print(f"Crossword Engine UI running at http://{args.host}:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
