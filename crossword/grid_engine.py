from __future__ import annotations

from dataclasses import dataclass, field

from crossword.backtracking import solve_crossword
from crossword.grid_validator import validate_grid_solution
from crossword.numbering import extract_numbered_runs
from crossword.placement import GridState
from crossword.scoring import score_grid_layout
from schemas.candidates import CandidatePool, CrosswordCandidate
from schemas.grid_solution import GridSolution, GridWord, SolverMetadata
from schemas.puzzle import Source, WORD_COUNT


@dataclass
class GridEngineConfig:
    max_search_nodes: int = 50000
    max_solutions: int = 5
    max_candidates_considered: int = 24


@dataclass
class GridSolveResult:
    success: bool
    solution: GridSolution | None = None
    failure_category: str | None = None
    diagnostics: list[str] = field(default_factory=list)
    nodes_explored: int = 0
    backtracks: int = 0


class GridEngine:
    def __init__(self, config: GridEngineConfig | None = None) -> None:
        self.config = config or GridEngineConfig()

    def build(self, pool: CandidatePool, puzzle_id: str) -> GridSolveResult:
        eligible: list[CrosswordCandidate] = []
        seen_answers: set[str] = set()
        for c in pool.candidates:
            if c.grounding_status != "grounded":
                continue
            if c.source.published_date != pool.news_date:
                continue
            if not (3 <= len(c.answer) <= 9) or c.answer in seen_answers:
                continue
            seen_answers.add(c.answer)
            eligible.append(c)

        if len(eligible) < WORD_COUNT:
            return GridSolveResult(
                success=False,
                failure_category="insufficient_candidates",
                diagnostics=[
                    f"Insufficient candidates: exactly {WORD_COUNT} valid crossword entries are required "
                    f"(found {len(eligible)} eligible out of {len(pool.candidates)})."
                ],
            )

        bt = solve_crossword(
            eligible,
            max_search_nodes=self.config.max_search_nodes,
            max_solutions=self.config.max_solutions,
            max_candidates_considered=self.config.max_candidates_considered,
        )

        if not bt.solutions:
            return GridSolveResult(
                success=False,
                failure_category=bt.status,
                diagnostics=[
                    f"Solver finished with status '{bt.status}' after {bt.stats.nodes_explored} nodes "
                    f"and {bt.stats.backtracks} backtracks."
                ],
                nodes_explored=bt.stats.nodes_explored,
                backtracks=bt.stats.backtracks,
            )

        cands_by_id = {c.candidate_id: c for c in eligible}
        best_placements = max(
            bt.solutions,
            key=lambda sol: (
                score_grid_layout(sol, cands_by_id),
                tuple(p.candidate_id for p in sol),
            ),
        )
        best_score = score_grid_layout(best_placements, cands_by_id)

        state = GridState()
        for pw in best_placements:
            state.place_word(pw)
        grid = state.to_grid_strings()
        runs = extract_numbered_runs(grid)

        placements_by_pos = {(pw.direction, pw.row + 1, pw.col + 1): pw for pw in best_placements}
        grid_words: list[GridWord] = []
        for run_id, run in runs.items():
            pw = placements_by_pos[(run.direction, run.row, run.col)]
            cand = cands_by_id[pw.candidate_id]
            grid_words.append(
                GridWord(
                    id=run_id,
                    direction=run.direction,
                    row=run.row,
                    col=run.col,
                    answer=run.answer,
                    clue=cand.clue,
                    topic=cand.topic,
                    source=Source(
                        title=cand.source.title,
                        url=cand.source.url,
                        published_date=cand.source.published_date,
                    ),
                )
            )

        solution = GridSolution(
            puzzle_id=puzzle_id,
            news_date=pool.news_date,
            grid=grid,
            words=grid_words,
            selected_candidate_ids=[pw.candidate_id for pw in best_placements],
            solver_metadata=SolverMetadata(
                nodes_explored=bt.stats.nodes_explored,
                backtracks=bt.stats.backtracks,
                pool_size=len(pool.candidates),
                eligible_count=len(eligible),
                max_search_nodes=self.config.max_search_nodes,
                grid_score=best_score,
                status="solved",
            ),
        )

        val = validate_grid_solution(solution)
        if not val.valid:
            return GridSolveResult(
                success=False,
                failure_category="validation_failed",
                diagnostics=val.errors,
                nodes_explored=bt.stats.nodes_explored,
                backtracks=bt.stats.backtracks,
            )

        solution = solution.model_copy(
            update={
                "validation_summary": {
                    "valid": True,
                    "intersections": val.intersections,
                    "word_count": len(solution.words),
                }
            }
        )
        return GridSolveResult(
            success=True,
            solution=solution,
            nodes_explored=bt.stats.nodes_explored,
            backtracks=bt.stats.backtracks,
        )
