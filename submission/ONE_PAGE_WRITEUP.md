# Build a Crossword Engine That Learns — One-Page Technical Writeup

## 1. Key Architecture & Model Choices
- **Two-Agent Separation with Strict Isolation:** The **Creator Agent** (`agents/creator.py`) extracts grounded candidate answers/clues from full daily news, while the **Player Agent** (`agents/player_session.py`) simulates three fixed personas (`sports_fan`, `entertainment_fan`, `current_affairs_fan`) using an allowlisted `PlayerPuzzleView` (`#` and `_` only) and `PersonaNewsContext` (full text only for permitted topics; headlines otherwise).
- **LLM & News Providers:** Used **Gemini (`gemini-flash-lite-latest`)** via a provider-agnostic `LLMProvider` interface for fast structured JSON generation, and **The Guardian Open Platform** via `NewsProvider` for historical date-range queries (`from-date`/`to-date`), exact `webPublicationDate`, and full `bodyText`.
- **Deterministic 9×9 Grid Engine:** Used a deterministic backtracking CSP solver (`crossword/backtracking.py`) with crossing-potential ordering, lossless `ref_counts` state restoration, reading-order numbering, white-cell & word-graph BFS connectivity, and accidental-entry prevention.

## 2. Rejected Alternatives
- **LLM-based grid layout:** Rejected because LLMs frequently violate 2D crossing, boundary, and connectivity constraints.
- **Generic RSS feeds:** Rejected because RSS feeds lack reliable historical-date querying and often truncate article bodies.
- **LangChain / LangGraph / Databases:** Rejected to avoid unnecessary abstraction overhead; Pydantic v2 + JSON/JSONL persistence is simpler, auditable, and deterministic.

## 3. What the Creator Learned (5-Round Live Training)
Across 5 live training rounds (`2026-12-20` to `2026-12-24`), the `LearningController` updated `CreatorPolicy` (`revision 0 -> 4`) based on actual persona gameplay:
- **Round 1 (`2026-12-20`):** `sports_fan=1`, `entertainment_fan=1`, `current_affairs_fan=6` (`mixed`) → `word_familiarity`, `clue_directness`, `clue_specificity` nudged `0.50 -> 0.54` (`rev 0 -> 1`).
- **Round 2 (`2026-12-21`):** `sports_fan=4`, `entertainment_fan=5`, `current_affairs_fan=5` (`mixed`) → no-op (`rev 1 -> 1`).
- **Round 3 (`2026-12-22`):** `sports_fan=4`, `entertainment_fan=6`, `current_affairs_fan=4` (`mixed`) → nudged `0.54 -> 0.58` (`rev 1 -> 2`).
- **Round 4 (`2026-12-23`):** `1, 1, 4` (`too_hard`) → increased `0.58 -> 0.66` (`rev 2 -> 3`).
- **Round 5 (`2026-12-24`):** `1, 4, 4` (`too_hard`) → increased `0.66 -> 0.74` (`rev 3 -> 4`).

## 4. Did It Improve & Limitations
- The Creator systematically shifted toward more familiar words and direct, specific clues (`0.50 -> 0.74`) when personas struggled. However, 5 rounds across different news dates is a small sample, and news-day topic skew (e.g., fewer sports articles on a given day) strongly affects `sports_fan` (3-miss limit).
- **Where the Simulated Player Differs from a Real Person:** (1) The simulated player has no memory or cross-word deduction intuition beyond revealed crossing letters, (2) it attempts at most one guess per word, and (3) it relies strictly on the provided news context rather than general trivia or lateral wordplay.
