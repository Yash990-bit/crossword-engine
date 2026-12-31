from __future__ import annotations

from datetime import date
from pathlib import Path

from agents.creator import CreatorAgent
from agents.llm.base import LLMConfig, LLMProvider
from agents.player_runner import run_all_personas
from agents.puzzle_assembler import assemble_puzzle
from crossword.grid_engine import GridEngine, GridEngineConfig
from evaluation.evaluator import evaluate_puzzle
from evaluation.validator import validate_puzzle_file
from learning.controller import LearningController
from learning.improvement_log import ImprovementLogger
from learning.policy_store import PolicyStore
from news.collector import NewsCollector
from news.providers.base import NewsProvider
from schemas.evaluation import ImprovementLogEntry, PuzzleEvaluation
from schemas.policy import CreatorPolicy
from schemas.puzzle import Puzzle


def _check_no_synthetic_in_production(puzzle: Puzzle, llm_name: str, production_mode: bool) -> None:
    if not production_mode:
        return
    if llm_name.startswith("fake"):
        raise ValueError(f"Synthetic LLM provider '{llm_name}' is forbidden in production mode")
    for w in puzzle.words:
        if "example.com" in w.source.url or "synth.local" in w.source.url:
            raise ValueError(f"Synthetic URL '{w.source.url}' is forbidden in production mode")


def execute_puzzle_pipeline(
    puzzle_id: str,
    news_date: date,
    news_provider: NewsProvider,
    creator_llm: LLMProvider,
    player_llm: LLMProvider,
    policy: CreatorPolicy,
    output_puzzle_path: Path,
    max_grid_search_nodes: int = 50000,
    production_mode: bool = True,
) -> Puzzle:
    collector = NewsCollector(provider=news_provider)
    bundle, _ = collector.collect(news_date, limit=25)
    if not bundle.articles:
        raise RuntimeError(f"No accepted news articles for {news_date.isoformat()}")

    creator = CreatorAgent(llm=creator_llm, config=LLMConfig(min_viable_candidates=8, candidate_limit=30, max_article_chars=1500))
    grid_res = None
    last_grid_err = ""
    for _ in range(2):
        gen_res = creator.generate_candidates(bundle, policy)
        if gen_res.status != "success" or gen_res.pool is None:
            last_grid_err = f"Creator failed for {news_date.isoformat()}: {gen_res.warnings}"
            continue
        grid_res = GridEngine(GridEngineConfig(max_search_nodes=max_grid_search_nodes, max_solutions=1)).build(
            gen_res.pool, puzzle_id=puzzle_id
        )
        if grid_res.success and grid_res.solution is not None:
            break
        last_grid_err = f"GridEngine failed for {puzzle_id}: {grid_res.diagnostics}"
    if grid_res is None or not grid_res.success or grid_res.solution is None:
        raise RuntimeError(last_grid_err)

    plays = run_all_personas(grid_res.solution, bundle, player_llm)
    puzzle = assemble_puzzle(grid_res.solution, plays)
    _check_no_synthetic_in_production(puzzle, creator_llm.name, production_mode)

    output_puzzle_path.parent.mkdir(parents=True, exist_ok=True)
    output_puzzle_path.write_text(puzzle.model_dump_json(indent=2), encoding="utf-8")

    val = validate_puzzle_file(output_puzzle_path)
    if not val.is_valid:
        raise RuntimeError(f"Puzzle {puzzle_id} failed validation: {val.errors}")
    return puzzle


def run_training_round(
    round_num: int,
    news_date: date,
    news_provider: NewsProvider,
    creator_llm: LLMProvider,
    player_llm: LLMProvider,
    policy_store: PolicyStore,
    logger: ImprovementLogger,
    output_dir: Path,
    max_grid_search_nodes: int = 50000,
    production_mode: bool = True,
) -> tuple[Puzzle, PuzzleEvaluation, CreatorPolicy]:
    puzzle_id = f"training-{round_num}"
    puzzle_path = output_dir / f"{puzzle_id}.json"
    policy = policy_store.load()

    puzzle = execute_puzzle_pipeline(
        puzzle_id=puzzle_id,
        news_date=news_date,
        news_provider=news_provider,
        creator_llm=creator_llm,
        player_llm=player_llm,
        policy=policy,
        output_puzzle_path=puzzle_path,
        max_grid_search_nodes=max_grid_search_nodes,
        production_mode=production_mode,
    )

    evaluation = evaluate_puzzle(puzzle, evaluation_id=f"round-{round_num}-{news_date.isoformat()}")
    feedback, updated_policy = LearningController().compute_update(evaluation, policy)

    entry = ImprovementLogEntry(
        evaluation_id=evaluation.evaluation_id,
        puzzle_id=puzzle.puzzle_id,
        news_date=puzzle.news_date,
        previous_revision=policy.metadata.revision,
        new_revision=updated_policy.metadata.revision,
        persona_solved={pe.persona_id: pe.words_solved for pe in evaluation.persona_evaluations},
        persona_statuses=feedback.persona_statuses,
        overall_status=evaluation.overall_status,
        hard_words=feedback.hard_words,
        easy_words=feedback.easy_words,
        changed_fields=feedback.recommended_adjustments,
        update_applied=feedback.update_justified,
        reason=feedback.no_update_reason or (feedback.evidence[0] if feedback.evidence else ""),
    )

    if feedback.update_justified:
        policy_store.save(updated_policy)
    logger.append(entry)
    return puzzle, evaluation, updated_policy
