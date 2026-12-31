# Requirements Traceability Matrix

| Requirement ID | Assignment requirement | Planned module | Validation method | Priority | Status |
|---|---|---|---|---|---|
| REQ-01 | Grid size exactly 9×9 | `crossword/grid_engine.py`, `schemas/puzzle.py` | Unit test + `check_puzzle.py` | P0 | Grid Engine Verified |
| REQ-02 | Exactly 8 words per puzzle | `crossword/grid_engine.py`, `schemas/puzzle.py` | Unit test + `check_puzzle.py` | P0 | Grid Engine Verified |
| REQ-03 | All 8 words connected in grid | `crossword/connectivity.py`, `schemas/puzzle.py` | BFS/DFS connectivity test + `check_puzzle.py` | P0 | Grid Engine Verified |
| REQ-04 | Valid Across/Down placements & crossing letters | `crossword/placement.py`, `schemas/puzzle.py` | Grid consistency unit test + `check_puzzle.py` | P0 | Grid Engine Verified |
| REQ-05 | Standard crossword numbering & 1-based coords | `crossword/numbering.py`, `schemas/puzzle.py` | Numbering unit test + `check_puzzle.py` | P0 | Grid Engine Verified |
| REQ-06 | No duplicate answers; A–Z uppercase; length >= 3 | `news/processor.py`, `schemas/puzzle.py` | Schema & processor unit tests + `check_puzzle.py` | P0 | Schema & Validator Verified |
| REQ-07 | Answers & clues grounded in that day's news | `agents/creator.py`, `agents/grounding.py` | Grounding unit tests + candidate schema | P0 | Offline Grounding Verified |
| REQ-08 | Verifiable source URL & `published_date == news_date` | `news/collector.py`, `news/date_verifier.py` | HTTP/date verification test + `check_puzzle.py` | P0 | News Collection Verified |
| REQ-09 | Three fixed personas (`sports_fan`, `entertainment_fan`, `current_affairs_fan`) | `agents/personas.py`, `agents/player.py` | Persona config & integration tests + `check_puzzle.py` | P0 | Offline Verified |
| REQ-10 | Persona-specific article access (full vs. headlines only) | `agents/persona_context.py` | Information-isolation unit test | P0 | Offline Verified |
| REQ-11 | Player never receives answer key | `agents/player_view.py`, `agents/player_session.py` | Payload inspection test | P0 | Offline Verified |
| REQ-12 | Player has no memory between puzzles; personas never change | `agents/personas.py`, `agents/player_session.py` | Statelessness unit test | P0 | Offline Verified |
| REQ-13 | Empty guesses count as misses; correct guess resets streak | `agents/player_session.py` | Miss-streak unit test | P0 | Offline Verified |
| REQ-14 | Stop immediately at miss limit (3, 4, 6) & set `gave_up` | `agents/player_session.py` | Give-up unit test + `check_puzzle.py` | P0 | Offline Verified |
| REQ-15 | 5 training rounds on 5 different dates via single command | `orchestration/train.py` | 5-round integration test | P0 | Planned |
| REQ-16 | Automatic creator policy update & persistence between rounds | `learning/controller.py`, `learning/policy_store.py` | Policy update & persistence tests | P0 | Step 7 Verified |
| REQ-17 | Code-written improvement log (no LLM fabrication) | `learning/improvement_log.py`, `logs/improvement_log.jsonl` | Log schema & diff verification test | P0 | Step 7 Verified |
| REQ-18 | Final evaluation on 3 unseen dates (incl. day before submission) | `orchestration/evaluate_final.py`, `final/` | Final evaluation test + `check_puzzle.py` | P0 | Planned |
