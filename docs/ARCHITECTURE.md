# System Architecture

## 1. High-Level Overview

The system is a modular Python pipeline with strict separation between **Creator (Agent 1)**, **Player (Agent 2)**, **Evaluation**, and **Learning**.

```mermaid
flowchart TD
    N[News Collector] -->|Articles + Headlines + Dates| P[News Processor & Answer Extractor]
    Pol[(Persistent Creator Policy)] --> P
    P -->|Candidate Words, Clues, Topics, Sources| G[Deterministic 9x9 Grid Engine]
    G -->|Puzzle JSON + Answer Key| B{Strict Isolation Boundary}
    
    B -->|Clues + Grid Skeleton + Persona-Filtered News| PL[Player Agent: 3 Fixed Personas]
    PL -->|Play History: Attempts, Misses, Gave Up| EV[Evaluator]
    
    EV -->|Structured Feedback| LC[Learning Controller]
    LC -->|Updated Parameters| Pol
    LC -->|Round Metrics + Policy Diff| LOG[(Improvement Log JSONL)]
    
    EV -->|Full Puzzle + Plays JSON| VAL[Validator: check_puzzle.py + Factual/Behavioral Checks]
```

---

## 2. Component Responsibilities

### 1. News Collector (`news/`)
- Fetches real news articles for a target `news_date` (ISO `YYYY-MM-DD`).
- Extracts and normalizes: `title`, `url`, `published_date`, `topic`, `headline`, and `full_text`.
- Enforces `published_date == news_date`, deduplicates articles, and rejects unreachable/empty sources.

### 2. News Processor & Answer Extractor (`agents/creator.py`, `news/processor.py`)
- Uses an LLM with structured outputs to extract candidate answers (`A–Z`, length `>= 3`), assign topics, and draft clues grounded in `full_text`.
- Guided by the **Creator Policy** (e.g., target topic distribution, word familiarity/commonness, clue directness).
- Verifies that every answer/clue is supported by the source text and contains no clue-answer leakage.

### 3. Crossword Grid Engine (`crossword/grid_engine.py`)
- **100% deterministic** backtracking/constraint-satisfaction solver.
- Places **exact 8 words** on a **9×9** grid.
- Enforces: matching crossing letters, single connected component, no accidental extra words (no uncrossed adjacent parallel letters), standard reading-order crossword numbering, and 1-based `(row, col)` coordinates.

### 4. Strict Creator/Player Isolation Boundary (`orchestration/runner.py`)
- **Creator** produces the complete puzzle (including `answer` and `source`).
- **Player** receives **only**:
  - `grid` skeleton (black squares `#` and blank white squares `_`, no letters).
  - `words` metadata (`id`, `direction`, `row`, `col`, `length`, `clue`, `topic` — **no `answer`**).
  - **Persona-filtered news context**: `full_text` only for the persona's permitted topics; `headline` only for all other topics.

### 5. Player Agent (`agents/player.py`)
- Simulates `sports_fan` (limit 3), `entertainment_fan` (limit 4), and `current_affairs_fan` (limit 6).
- Stateless across puzzles (no memory between rounds).
- Tracks consecutive misses, resets streak on correct guess, counts empty guesses as misses, and halts immediately when `consecutive_misses == miss_limit` (`gave_up = True`).

### 6. Evaluator (`evaluation/evaluator.py`)
- Computes per-persona `words_solved`, miss streaks, give-up status, and distance from the `5–6` target.
- Identifies failure patterns by topic, word length, and clue directness.

### 7. Learning Controller (`learning/controller.py`)
- Reads structured evaluation feedback and updates the **Persistent Creator Policy** (`policies/creator_policy.json`).
- Adjusts concrete parameters: topic weights, target word familiarity/commonness, clue directness/hinting level, and difficulty calibration.
- Never modifies the Player Agent.
- Appends a deterministic, code-generated record to `logs/improvement_log.jsonl`.

### 8. Orchestrator (`orchestration/`)
- **Training Pipeline:** Single command runs 5 rounds on 5 distinct `news_date`s, persisting policy updates and improvement logs automatically.
- **Final Evaluation Pipeline:** Runs the learned policy on 3 unseen `news_date`s (including the day before submission), simulates all 3 personas, and runs `check_puzzle.py` + additional factual/behavioral checks.
