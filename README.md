# crossword-engine

Self-improving news crossword engine and fixed 3-persona player simulator.

## Current Implementation Status
- **Step 1 (Completed):** Assignment audit, architecture, and implementation roadmap (`docs/`).
- **Step 2 (Completed):** Python project configuration (`pyproject.toml`), Pydantic v2 schemas (`schemas/puzzle.py`, `schemas/policy.py`), validator wrapper (`evaluation/validator.py`), and 35 unit tests (`tests/`).
- **Steps 3–8 (Not Yet Implemented):** News collection, deterministic 9×9 grid engine, player agent, creator agent, learning controller, 5-round training, and 3-puzzle final evaluation.

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running the Validator & Tests
```bash
# Run original assignment validator
python check_puzzle.py sample_puzzle.json

# Run unit test suite
python -m pytest -v
```

## Project Structure
```text
crossword-engine/
├── schemas/
│   ├── __init__.py
│   ├── puzzle.py
│   └── policy.py
├── evaluation/
│   ├── __init__.py
│   └── validator.py
├── tests/
│   ├── __init__.py
│   ├── test_puzzle_schema.py
│   ├── test_policy_schema.py
│   └── test_validator.py
├── docs/
├── check_puzzle.py
├── sample_puzzle.json
├── pyproject.toml
└── README.md
```
