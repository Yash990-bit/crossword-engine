# Implementation Roadmap (Steps 2–8)

## Overview
Development proceeds bottom-up: **Schemas & Validator → News Pipeline → Grid Engine → Player Agent → Creator & Learning → Orchestrator & 5-Round Training → Final 3-Puzzle Evaluation**.

| Step | Focus | Key Modules | Dependencies | Testing Gate |
|---|---|---|---|---|
| **Step 2** | Schemas, Config & Validator Contract | `schemas/`, `evaluation/validator.py`, `docs/` | None | Unit tests for JSON schema, coordinate/numbering rules, and `check_puzzle.py` compatibility. |
| **Step 3** | News Collection & Processing | `news/collector.py`, `news/processor.py` | Step 2 | Tests for date filtering, deduplication, headline/full-text separation, and live URL/date verification. |
| **Step 4** | Deterministic 9×9 Grid Engine | `crossword/grid_engine.py`, `crossword/numbering.py` | Step 2 | Unit tests for 8-word placement, connectivity, no accidental extra words, and reading-order numbering. |
| **Step 5** | Player Agent & Isolation Boundary | `agents/player.py`, `orchestration/isolation.py` | Step 2, Step 3 | Tests for persona topic access, answer-key isolation, miss-streak reset, empty-guess misses, and give-up limits (3, 4, 6). |
| **Step 6** | Creator Agent & Learning Controller | `agents/creator.py`, `learning/controller.py`, `policies/` | Step 2, Step 3, Step 4 | Mocked-LLM tests for clue grounding, policy parameter updates, persistence, and JSONL improvement logging. |
| **Step 7** | Orchestrator & 5-Round Training | `orchestration/train.py` | Steps 2–6 | End-to-end 5-round automated run on 5 distinct dates with verified policy evolution and `improvement_log.jsonl`. |
| **Step 8** | Final 3-Puzzle Evaluation & Audit | `orchestration/evaluate_final.py`, `final/` | Step 7 | Run on 3 unseen dates (including day before submission); pass `check_puzzle.py` + factual/behavioral checks. |

## Completion Criteria
- Single command executes all 5 training rounds with zero manual intervention.
- All 3 final puzzles pass `check_puzzle.py` and supplementary factual/isolation checks.
- `logs/improvement_log.jsonl` documents real, code-generated policy updates across all 5 rounds.
