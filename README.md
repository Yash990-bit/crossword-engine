# crossword-engine

Self-improving news crossword engine and fixed 3-persona player simulator.

## Current Implementation Status
- **Step 1 (Completed):** Assignment audit, architecture, and implementation roadmap (`docs/`).
- **Step 2 (Completed):** Python project configuration (`pyproject.toml`), Pydantic v2 schemas (`schemas/puzzle.py`, `schemas/policy.py`), validator wrapper (`evaluation/validator.py`), and 40 unit tests.
- **Step 3 (Completed, offline):** Real news collection (`news/`), Guardian Open Platform provider, HTML/JSON-LD article extraction, exact publication-date verification, deterministic topic classification, deduplication, atomic JSON storage, and CLI (`news/cli.py`).
- **Step 4 (Completed, offline):** AI Crossword Creator Agent (`agents/`), Gemini structured-output LLM provider, deterministic evidence grounding, prompt-injection delimiters, candidate ranking, atomic candidate storage (`data/candidates/`), and Creator CLI (`agents/creator_cli.py`).
- **Step 5 (Completed):** Deterministic 9×9 Crossword Grid Engine (`crossword/`), backtracking, reading-order numbering, connectivity, accidental-entry prevention, layout scoring, `GridSolution` schema (`schemas/grid_solution.py`), and CLI (`crossword/cli.py`).
- **Step 6 (Completed, offline):** Fixed 3-persona Player Agent (`agents/personas.py`, `player_view.py`, `persona_context.py`, `player.py`, `player_session.py`, `player_runner.py`, `puzzle_assembler.py`, `player_cli.py`) with strict answer-key isolation, miss-streak/give-up enforcement (`3`, `4`, `6`), and final `Puzzle` assembly passing `check_puzzle.py`.
- **Steps 7–8 (Not Yet Implemented):** Gameplay Evaluator, Learning Controller, 5-round training, and 3-puzzle final evaluation.

## Running CLIs, Validator & Tests
```bash
# Simulate 3 personas playing a GridSolution and assemble final Puzzle JSON
.venv/bin/python -m agents.player_cli \
  --grid-solution data/grid_solutions/2026-12-30/training-1.json \
  --news-bundle data/news/2026-12-30.json \
  --output data/final/training-1.json

# Run original assignment validator
.venv/bin/python check_puzzle.py sample_puzzle.json

# Run full unit test suite (Steps 2–6)
.venv/bin/python -m pytest -v
```
