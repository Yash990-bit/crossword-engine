from __future__ import annotations

from dataclasses import dataclass

from schemas.puzzle import DirectionType, GRID_SIZE


@dataclass(frozen=True)
class NumberedRun:
    id: str
    direction: DirectionType
    row: int  # 1-based
    col: int  # 1-based
    answer: str


def extract_numbered_runs(grid: list[str]) -> dict[str, NumberedRun]:
    """Scan a 9x9 grid in reading order and assign standard crossword numbers."""
    def at(r: int, c: int) -> str:
        return grid[r][c] if 0 <= r < GRID_SIZE and 0 <= c < GRID_SIZE else "#"

    runs: dict[str, NumberedRun] = {}
    n = 0
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            if at(r, c) == "#":
                continue
            starts: list[tuple[DirectionType, str]] = []
            for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                    w, y, x = "", r, c
                    while at(y, x) != "#":
                        w += at(y, x)
                        y += dr
                        x += dc
                    starts.append((d, w))  # type: ignore[arg-type]
            if starts:
                n += 1
                for d, w in starts:
                    run_id = f"{n}{d[0].upper()}"
                    runs[run_id] = NumberedRun(
                        id=run_id,
                        direction=d,
                        row=r + 1,
                        col=c + 1,
                        answer=w,
                    )
    return runs
