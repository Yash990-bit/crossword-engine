from __future__ import annotations

from dataclasses import dataclass

from crossword.placement import GridState, PlacedWord
from schemas.candidates import CrosswordCandidate
from schemas.puzzle import DirectionType, GRID_SIZE, WORD_COUNT


@dataclass
class SearchStats:
    nodes_explored: int = 0
    backtracks: int = 0
    limit_reached: bool = False


@dataclass
class BacktrackResult:
    status: str  # "solved" | "exhausted" | "search_limit_reached"
    solutions: list[list[PlacedWord]]
    stats: SearchStats


def solve_crossword(
    candidates: list[CrosswordCandidate],
    max_search_nodes: int = 50000,
    max_solutions: int = 5,
    max_candidates_considered: int = 24,
) -> BacktrackResult:
    def _crossing_potential(cand: CrosswordCandidate) -> int:
        letters = set(cand.answer)
        return sum(1 for other in candidates if other.candidate_id != cand.candidate_id and (letters & set(other.answer)))

    ordered = sorted(
        candidates,
        key=lambda c: (-_crossing_potential(c), -c.quality_score, -c.word_length, c.candidate_id),
    )[:max_candidates_considered]

    state = GridState()
    stats = SearchStats()
    solutions: list[list[PlacedWord]] = []
    seen_solutions: set[frozenset[tuple[str, DirectionType, int, int]]] = set()
    visited_states: set[frozenset[tuple[str, DirectionType, int, int]]] = set()
    used_indices: set[int] = set()

    def _generate_seed_placements(cand: CrosswordCandidate) -> list[PlacedWord]:
        L = len(cand.answer)
        placements: list[PlacedWord] = []
        for direction in ("across", "down"):
            for r in range(GRID_SIZE):
                for c in range(GRID_SIZE):
                    if direction == "across" and c + L > GRID_SIZE:
                        continue
                    if direction == "down" and r + L > GRID_SIZE:
                        continue
                    placements.append(
                        PlacedWord(
                            candidate_id=cand.candidate_id,
                            answer=cand.answer,
                            direction=direction,  # type: ignore[arg-type]
                            row=r,
                            col=c,
                        )
                    )
        # Prefer seeds whose midpoint is closest to grid center (4, 4).
        def _dist(pw: PlacedWord) -> float:
            mr = pw.row + (len(pw.answer) - 1) / 2.0 if pw.direction == "down" else float(pw.row)
            mc = pw.col + (len(pw.answer) - 1) / 2.0 if pw.direction == "across" else float(pw.col)
            return abs(mr - 4.0) + abs(mc - 4.0)

        placements.sort(key=_dist)
        return placements

    def _generate_crossing_placements(cand: CrosswordCandidate) -> list[PlacedWord]:
        seen: set[tuple[DirectionType, int, int]] = set()
        results: list[PlacedWord] = []
        ans = cand.answer
        for pw in state.placements:
            p_dr, p_dc = (0, 1) if pw.direction == "across" else (1, 0)
            new_dir: DirectionType = "down" if pw.direction == "across" else "across"
            n_dr, n_dc = (0, 1) if new_dir == "across" else (1, 0)

            for pi, pch in enumerate(pw.answer):
                pr = pw.row + p_dr * pi
                pc = pw.col + p_dc * pi
                for ni, nch in enumerate(ans):
                    if pch != nch:
                        continue
                    nr = pr - n_dr * ni
                    nc = pc - n_dc * ni
                    key = (new_dir, nr, nc)
                    if key in seen:
                        continue
                    seen.add(key)
                    if state.can_place(ans, new_dir, nr, nc, require_crossing=True):
                        results.append(
                            PlacedWord(
                                candidate_id=cand.candidate_id,
                                answer=ans,
                                direction=new_dir,
                                row=nr,
                                col=nc,
                            )
                        )
        return results

    def _search(depth: int) -> None:
        if len(solutions) >= max_solutions or stats.limit_reached:
            return
        if depth == WORD_COUNT:
            sol_key = frozenset(
                (p.candidate_id, p.direction, p.row, p.col) for p in state.placements
            )
            if sol_key not in seen_solutions:
                seen_solutions.add(sol_key)
                solutions.append(list(state.placements))
            return

        if depth == 0:
            for idx, cand in enumerate(ordered):
                if len(solutions) >= max_solutions or stats.limit_reached:
                    return
                for pw in _generate_seed_placements(cand):
                    if len(solutions) >= max_solutions or stats.limit_reached:
                        return
                    state_key = frozenset([(pw.candidate_id, pw.direction, pw.row, pw.col)])
                    if state_key in visited_states:
                        continue
                    visited_states.add(state_key)
                    stats.nodes_explored += 1
                    if stats.nodes_explored >= max_search_nodes:
                        stats.limit_reached = True
                        return
                    state.place_word(pw)
                    used_indices.add(idx)
                    _search(1)
                    used_indices.remove(idx)
                    state.remove_word(pw)
                    stats.backtracks += 1
            return

        current_key = [
            (p.candidate_id, p.direction, p.row, p.col) for p in state.placements
        ]
        for idx, cand in enumerate(ordered):
            if idx in used_indices:
                continue
            if len(solutions) >= max_solutions or stats.limit_reached:
                return
            placements = _generate_crossing_placements(cand)
            for pw in placements:
                if len(solutions) >= max_solutions or stats.limit_reached:
                    return
                state_key = frozenset(current_key + [(pw.candidate_id, pw.direction, pw.row, pw.col)])
                if state_key in visited_states:
                    continue
                visited_states.add(state_key)
                stats.nodes_explored += 1
                if stats.nodes_explored >= max_search_nodes:
                    stats.limit_reached = True
                    return
                state.place_word(pw)
                used_indices.add(idx)
                _search(depth + 1)
                used_indices.remove(idx)
                state.remove_word(pw)
                stats.backtracks += 1

    _search(0)

    if solutions:
        status = "solved"
    elif stats.limit_reached:
        status = "search_limit_reached"
    else:
        status = "exhausted"

    return BacktrackResult(status=status, solutions=solutions, stats=stats)
