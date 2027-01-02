# Crossword Engine 

An autonomous two-agent AI system that converts daily real-world news into valid, connected **9×9 crosswords** (8 words) and **self-improves its difficulty policy** across 5 training rounds using gameplay feedback from 3 fixed player personas.

---

## Architecture

```text
Guardian API (Historical News)
        │
        ▼
Creator Agent (Gemini + Evidence Grounding) ◄──── CreatorPolicy (policies/creator_policy.json)
        │                                                   ▲
        ▼                                                   │
Deterministic 9×9 Grid Engine (Backtracking CSP)            │
        │                                                   │
        ▼                                                   │
Strict Isolation Boundary (No Answer Key, Topic-Filtered)   │
        │                                                   │
        ▼                                                   │
3 Fixed Player Personas (Sports: 3, Ent: 4, CA: 6 misses)   │
        │                                                   │
        ▼                                                   │
Evaluator & LearningController ─────────────────────────────┘
        │
        ▼
logs/improvement_log.jsonl + submission/
```

### Key Design Choices
- **Real News Grounding:** Fetches date-verified articles via The Guardian Open Platform (`from-date`/`to-date`) and verifies every answer and evidence quote against source text (`agents/grounding.py`).
- **Deterministic 9×9 Grid Engine:** Uses backtracking with crossing-potential ordering, lossless `ref_counts` state restoration, reading-order numbering (`1A`, `1D`), white-cell & word-graph BFS connectivity, and accidental-entry prevention (`crossword/`).
- **Strict Player Isolation:** The Player Agent never sees the answer key; it receives only an allowlisted `PlayerPuzzleView` (`#` and `_` only) and `PersonaNewsContext` (full text only for permitted topics; headlines otherwise).
- **Self-Improvement Loop:** `LearningController` (`learning/controller.py`) updates `CreatorPolicy` (`word_familiarity`, `clue_directness`, `clue_specificity`) after each round based on whether personas solved `0–4` (`too_hard`), `5–6` (`on_target`), or `7–8` (`too_easy`).

---

## Quickstart

### 1. Setup
```bash
git clone https://github.com/Yash990-bit/crossword-engine.git
cd crossword-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Configure API Keys
```bash
export GUARDIAN_API_KEY="your_guardian_api_key"
export GEMINI_API_KEY="your_gemini_api_key"
```

---

## Running the System

### Launch Interactive Web UI (Play, Persona Replay & Learning Loop)
```bash
.venv/bin/python -m ui.server
```
Open `http://127.0.0.1:8765` to play any generated crossword, step through each persona's attempts and miss streaks, and inspect the 5-round self-improvement chart and learned lessons (zero extra dependencies).

### Run Automated Test Suite (140 tests)
```bash
.venv/bin/python -m pytest -v
```

### Run 5-Round Automatic Training
```bash
.venv/bin/python -m orchestration.train --config config/training.json
```
*(Supports `--resume` to continue from `data/training/run_state.json` without duplicating rounds.)*

### Run 3-Puzzle Final Evaluation (Frozen Policy)
```bash
.venv/bin/python -m orchestration.final_evaluation --config config/final_evaluation.json
```

### Validate Final Puzzles
```bash
.venv/bin/python check_puzzle.py \
  submission/puzzles/final-1.json \
  submission/puzzles/final-2.json \
  submission/puzzles/final-3.json
```

---

## Submission Deliverables
- **Final Puzzles:** `submission/puzzles/final-1.json`, `final-2.json`, `final-3.json` (all `PASS check_puzzle.py`, real Guardian URLs for `2026-12-30`, `2026-12-31`, `2027-01-01`)
- **Improvement Log:** `submission/improvement_log.jsonl` & `submission/training_report.md`
- **One-Page Writeup:** `submission/ONE_PAGE_WRITEUP.md`
- **Manifest:** `submission/manifest.json`

## Credits
- `check_puzzle.py` and `sample_puzzle.json` are the original starter/validator files provided by **dubdub** as part of the AI Engineer Intern assignment (kept unmodified).
- Live news articles fetched via [The Guardian Open Platform](https://open-platform.theguardian.com/).
