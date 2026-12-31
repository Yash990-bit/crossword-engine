# Requirements Traceability Matrix

| Requirement ID | Assignment requirement | Planned module | Validation method | Priority | Status |
|---|---|---|---|---|---|
| REQ-01 | Grid size exactly 9×9 | `crossword/grid_engine.py`, `schemas/puzzle.py` | Unit test + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-02 | Exactly 8 words per puzzle | `crossword/grid_engine.py`, `schemas/puzzle.py` | Unit test + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-03 | All 8 words connected in grid | `crossword/grid_engine.py`, `schemas/puzzle.py` | BFS/DFS connectivity test + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-04 | Valid Across/Down placements & crossing letters | `crossword/grid_engine.py`, `schemas/puzzle.py` | Grid consistency unit test + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-05 | Standard crossword numbering & 1-based coords | `crossword/numbering.py`, `schemas/puzzle.py` | Numbering unit test + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-06 | No duplicate answers; A–Z uppercase; length >= 3 | `news/processor.py`, `schemas/puzzle.py` | Schema & processor unit tests + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-07 | Answers & clues grounded in that day's news | `agents/creator.py`, `agents/grounding.py` | Grounding unit tests + candidate schema | P0 | Offline Grounding Verified |
| REQ-08 | Verifiable source URL & `published_date == news_date` | `news/collector.py`, `news/date_verifier.py` | HTTP/date verification test + `check_puzzle.py` | P0 | News Collection Verified |
| REQ-09 | Three fixed personas (`sports_fan`, `entertainment_fan`, `current_affairs_fan`) | `agents/player.py` | Persona config & integration tests + `check_puzzle.py` | P0 | Planned |
| REQ-10 | Persona-specific article access (full vs. headlines only) | `orchestration/isolation.py`, `agents/player.py` | Information-isolation unit test | P0 | Planned |
| REQ-11 | Player never receives answer key | `orchestration/isolation.py` | Payload inspection test | P0 | Planned |
| REQ-12 | Player has no memory between puzzles; personas never change | `agents/player.py` | Statelessness unit test | P0 | Planned |
| REQ-13 | Empty guesses count as misses; correct guess resets streak | `agents/player.py` | Miss-streak unit test | P0 | Planned |
| REQ-14 | Stop immediately at miss limit (3, 4, 6) & set `gave_up` | `agents/player.py` | Give-up unit test + `check_puzzle.py` | P0 | Planned |
| REQ-15 | 5 training rounds on 5 different dates via single command | `orchestration/train.py` | 5-round integration test | P0 | Planned |
| REQ-16 | Automatic creator policy update & persistence between rounds | `learning/controller.py`, `policies/creator_policy.json` | Policy update & persistence tests | P0 | Planned |
| REQ-17 | Code-written improvement log (no LLM fabrication) | `learning/controller.py`, `logs/improvement_log.jsonl` | Log schema & diff verification test | P0 | Planned |
| REQ-18 | Final evaluation on 3 unseen dates (incl. day before submission) | `orchestration/evaluate_final.py`, `final/` | Final evaluation test + `check_puzzle.py` | P0 | Planned |
