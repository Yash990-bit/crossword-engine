# crossword-engine

Self-improving news crossword engine and fixed 3-persona player simulator.

## Current Implementation Status
- **Step 1 (Completed):** Assignment audit, architecture, and implementation roadmap (`docs/`).
- **Step 2 (Completed):** Python project configuration (`pyproject.toml`), Pydantic v2 schemas (`schemas/puzzle.py`, `schemas/policy.py`), validator wrapper (`evaluation/validator.py`), and 40 unit tests.
- **Step 3 (Completed, offline):** Real news collection (`news/`), Guardian Open Platform provider, HTML/JSON-LD article extraction, exact publication-date verification, deterministic topic classification, deduplication, atomic JSON storage, and CLI (`news/cli.py`).
- **Step 4 (Completed, offline):** AI Crossword Creator Agent (`agents/`), Gemini structured-output LLM provider, deterministic evidence grounding, prompt-injection delimiters, candidate ranking, atomic candidate storage (`data/candidates/`), and Creator CLI (`agents/creator_cli.py`).
- **Steps 5–8 (Not Yet Implemented):** Deterministic 9×9 grid engine, player agent, learning controller, 5-round training, and 3-puzzle final evaluation.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Environment Variables
Copy `.env.example` to `.env` (never commit `.env`):
- `GUARDIAN_API_KEY`: The Guardian Open Platform API key
- `GEMINI_API_KEY`: Google Gemini API key

## Running CLIs, Validator & Tests
```bash
# Collect news for a specific date
.venv/bin/python -m news.cli collect --date 2026-12-30

# Generate grounded crossword candidates from a verified NewsDayBundle
.venv/bin/python -m agents.creator_cli --date 2026-12-30

# Run original assignment validator
.venv/bin/python check_puzzle.py sample_puzzle.json

# Run full unit test suite (Steps 2–4)
.venv/bin/python -m pytest -v
```
