from __future__ import annotations

from dataclasses import dataclass

from schemas.puzzle import DirectionType, GRID_SIZE


@dataclass(frozen=True)
class PlacedWord:
    candidate_id: str
    answer: str
    direction: DirectionType
    row: int  # 0-based
    col: int  # 0-based


class GridState:
    """9x9 internal grid with reversible word placement."""

    def __init__(self) -> None:
        self.cells: list[list[str | None]] = [[None] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.ref_counts: list[list[int]] = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
        self.placements: list[PlacedWord] = []

    def can_place(
        self,
        answer: str,
        direction: DirectionType,
        row: int,
        col: int,
        require_crossing: bool = True,
    ) -> bool:
        length = len(answer)
        dr, dc = (0, 1) if direction == "across" else (1, 0)
        end_r = row + dr * (length - 1)
        end_c = col + dc * (length - 1)

        if row < 0 or col < 0 or end_r >= GRID_SIZE or end_c >= GRID_SIZE:
            return False

        # Check immediate before/after boundary cells (no extending existing words)
        prev_r, prev_c = row - dr, col - dc
        next_r, next_c = end_r + dr, end_c + dc
        if 0 <= prev_r < GRID_SIZE and 0 <= prev_c < GRID_SIZE and self.cells[prev_r][prev_c] is not None:
            return False
        if 0 <= next_r < GRID_SIZE and 0 <= next_c < GRID_SIZE and self.cells[next_r][next_c] is not None:
            return False

        # Prevent same-direction overlap
        for pw in self.placements:
            if pw.direction != direction:
                continue
            if direction == "across" and pw.row == row:
                if not (end_c < pw.col or col > pw.col + len(pw.answer) - 1):
                    return False
            if direction == "down" and pw.col == col:
                if not (end_r < pw.row or row > pw.row + len(pw.answer) - 1):
                    return False

        crossings = 0
        perp_dr, perp_dc = (1, 0) if direction == "across" else (0, 1)

        for i, ch in enumerate(answer):
            r = row + dr * i
            c = col + dc * i
            existing = self.cells[r][c]
            if existing is not None:
                if existing != ch:
                    return False
                crossings += 1
            else:
                # Non-crossing cell must not touch filled perpendicular neighbours (prevents accidental 2+ letter runs)
                for sign in (-1, 1):
                    nr, nc = r + sign * perp_dr, c + sign * perp_dc
                    if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE and self.cells[nr][nc] is not None:
                        return False

        if require_crossing and crossings == 0:
            return False
        return True

    def place_word(self, pw: PlacedWord) -> None:
        dr, dc = (0, 1) if pw.direction == "across" else (1, 0)
        for i, ch in enumerate(pw.answer):
            r = pw.row + dr * i
            c = pw.col + dc * i
            self.cells[r][c] = ch
            self.ref_counts[r][c] += 1
        self.placements.append(pw)

    def remove_word(self, pw: PlacedWord) -> None:
        dr, dc = (0, 1) if pw.direction == "across" else (1, 0)
        for i in range(len(pw.answer)):
            r = pw.row + dr * i
            c = pw.col + dc * i
            self.ref_counts[r][c] -= 1
            if self.ref_counts[r][c] == 0:
                self.cells[r][c] = None
        self.placements.pop()

    def to_grid_strings(self) -> list[str]:
        return [
            "".join(cell if cell is not None else "#" for cell in row)
            for row in self.cells
        ]
