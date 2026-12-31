from __future__ import annotations

from dataclasses import dataclass

from crossword.placement import PlacedWord
from schemas.puzzle import GRID_SIZE


@dataclass(frozen=True)
class ConnectivityReport:
    white_cells_connected: bool
    word_graph_connected: bool
    intersections: int
    word_components: int


def check_white_cell_connectivity(grid: list[str]) -> bool:
    cells = {(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE) if grid[r][c] != "#"}
    if not cells:
        return False
    seen: set[tuple[int, int]] = set()
    todo = [next(iter(cells))]
    while todo:
        r, c = todo.pop()
        if (r, c) in seen or (r, c) not in cells:
            continue
        seen.add((r, c))
        todo.extend([(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)])
    return seen == cells


def check_word_intersection_connectivity(placements: list[PlacedWord]) -> ConnectivityReport:
    n = len(placements)
    if n == 0:
        return ConnectivityReport(False, False, 0, 0)

    def cells_of(pw: PlacedWord) -> set[tuple[int, int]]:
        dr, dc = (0, 1) if pw.direction == "across" else (1, 0)
        return {(pw.row + dr * i, pw.col + dc * i) for i in range(len(pw.answer))}

    word_cells = [cells_of(pw) for pw in placements]
    adj: dict[int, set[int]] = {i: set() for i in range(n)}
    intersections = 0

    for i in range(n):
        for j in range(i + 1, n):
            if placements[i].direction == placements[j].direction:
                continue
            shared = word_cells[i] & word_cells[j]
            if shared:
                adj[i].add(j)
                adj[j].add(i)
                intersections += len(shared)

    visited: set[int] = set()
    components = 0
    for start in range(n):
        if start in visited:
            continue
        components += 1
        stack = [start]
        while stack:
            node = stack.pop()
            if node in visited:
                continue
            visited.add(node)
            stack.extend(adj[node] - visited)

    return ConnectivityReport(
        white_cells_connected=True,
        word_graph_connected=(components == 1),
        intersections=intersections,
        word_components=components,
    )
