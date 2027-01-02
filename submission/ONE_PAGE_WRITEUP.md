# Crossword Engine That Learns — One-Page Technical Writeup

**Author:** Yash Raghubanshi | **Repo:** `https://github.com/Yash990-bit/crossword-engine` | **Submission Date:** 2027-01-02

## 1. Key Architectural Choices
- **Single consistent model (`gemini-3.1-flash-lite`):** All 5 training rounds, all 3 final unseen-date puzzles, and the untrained baseline comparison ran on the same model (`gemini-3.1-flash-lite`).
- **Real, date-verified news (Guardian Open Platform):** `GuardianProvider` fetches three balanced topic buckets separately (`sport|football`, `film|music|culture|tv-and-radio`, `politics|business|technology|world`) for each exact `news_date` (`39` articles/day, typically `13/13/13`). A deterministic filter (`agents/content_filter.py`) skips distressing stories (crime victims, deaths, violence).
- **Grounded extraction with iterative retry:** The Creator (`agents/creator.py`) extracts candidates, keeps verified words across up to 4 extraction rounds (targeting 24 candidates, at most 1 word per article), and verifies every answer and verbatim `evidence_quote` against source text (`agents/grounding.py`).
- **Deterministic 9×9 CSP Grid Engine:** No LLM touches grid layout. `crossword/backtracking.py` uses center-ordered seeds, exact partial-state memoization (`visited_states`), lossless `ref_counts` backtracking, reading-order numbering (`1A`, `1D`), white-cell and word-graph BFS connectivity, and accidental-entry validation, scoring up to 5 valid grids to pick the best mix of words, topics, and crossings.
- **Strict player isolation:** The Player (`agents/player_session.py`) never sees the answer key. It receives only an allowlisted `PlayerPuzzleView` (`#` and `_` with revealed crossing letters only) and `PersonaNewsContext` (full text only for permitted topics; headlines otherwise). All 3 personas and miss limits (`sports_fan=3`, `entertainment_fan=4`, `current_affairs_fan=6`) stay fixed with zero cross-puzzle memory.

## 2. What I Rejected
- **LLM-generated grids:** Too unreliable for strict crossing, numbering, connectivity, and accidental-entry rules.
- **Numeric-only learning (`0.50 → 0.42`):** Numbers alone did not tell the Creator *why* a word failed. I added Gemini-extracted, word-specific lessons stored in `CreatorPolicy.lessons` (capped at the 6 most recent so stale opposing lessons drop off) and injected into the next round's prompt.
- **Recording API errors as misses:** Early runs risked counting transient HTTP 429/schema errors as misses, corrupting measurements.

## 3. Finding & Fixing a Measurement Bug
During audit, I found two bugs skewing player scores:
1. **No retries:** A player could never retry a wrong-guessed word after crossing letters were revealed, and was never shown its past wrong guesses or current pattern (e.g., `_A__E_`).
2. **Error masking:** Transient API errors risked counting as misses toward give-up limits.

Fixing both (allowing retries on unsolved words with `pattern` + `wrong_guesses_by_word`, counting each wrong guess as a miss, propagating `LLMError`, and adding HTTP 429 backoff) made the scores trustworthy. Fixing a seed-placement cap in `crossword/backtracking.py` also resolved 9 previously failing tests (`138 passed, 0 failed`).

## 4. What the Creator Learned (5 Real Training Rounds — `gemini-3.1-flash-lite`)
| Round | Date | Scores (Sports / Ent / CA) | Difficulty Param | Key Lesson Saved to Policy |
|---|---|---|---|---|
| 1 | 2026-12-23 | 7 / 8 / 7 | `0.50 → 0.42` | Increase difficulty of sports/CA clues; use more nuanced vocab. |
| 2 | 2026-12-24 | 7 / 7 / 6 | `0.42 → 0.38` | Reduce sports specificity (`VILLA`); make `CUSTARD` more accessible. |
| 3 | 2026-12-25 | 8 / 6 / 3 | `0.38` (mixed) | Broaden niche CA clues; give clearer synonyms for non-specialists. |
| 4 | 2026-12-26 | 8 / 8 / 8 | `0.38 → 0.30` | Use more abstract/wordplay clues and 2–3 harder terms. |
| 5 | 2026-12-27 | 2 / 7 / 2 | `0.30` (mixed) | Replace archaic terms (`BUNKUM`); balance accessibility across personas. |

## 5. Final Unseen-Date Puzzles & Honest Assessment
All 3 final puzzles use the frozen `revision=5` policy on `gemini-3.1-flash-lite` and pass `check_puzzle.py` with real Guardian URLs (no placeholder URLs, no obscure surnames):

| Puzzle | Date | Scores (Sports / Ent / CA) | Words |
|---|---|---|---|
| `final-1.json` | 2026-12-30 | `8 / 7 / 6` | `LEGEND, GENIUS, KITTEN, JOCKEY, COWS, CRAB, DARTS, ROBOT` |
| `final-2.json` | 2026-12-31 | `8 / 8 / 8` | `MADRID, DRAMA, STATUE, CRAZY, CHELSEA, ARSENAL, STING, ASSET` |
| `final-3.json` | 2027-01-01 | `8 / 8 / 8` | `RESORT, RIOT, ROBOT, TUXEDO, DARTS, DRAMA, CASTLE, STORM` |

**Honest untrained vs trained comparison (same 3 unseen dates, `gemini-3.1-flash-lite`):**
- **Untrained baseline** (earlier 3-day run on `gemini-3.1-flash-lite`, rev 0): `7/8/8`, `5/4/3`, `8/8/8` (`1/9` on target, `2/9` too hard, `6/9` too easy, mean `6.56`); fresh `2026-12-30` rerun before quota hit: `4/7/8`.
- **Trained (`rev 5`, 6 recent lessons):** `8/7/6`, `8/8/8`, `8/8/8` (`1/9` on target, **`0/9` too hard**, `8/9` too easy, mean `7.67`).

**Key takeaway:** Training eliminated `too_hard` failures on unseen days (`2/9 → 0/9`) and demonstrated genuine self-correction across rounds (lowering difficulty `0.50 → 0.30` when scores were too easy, then flagging `BUNKUM` as too archaic in Round 5). However, with the retry-enabled player and `gemini-3.1-flash-lite`, the simulated solver is strong enough that **both** creators still skew toward `7–8/8`. Tuning the Creator's clue style alone hit a ceiling against an LLM solver's encyclopedic memory — the next engineering step would be calibrated cryptic/multi-hop clues or human playtesting.

## 6. Where the Simulated Player Differs from a Real Human
- **Broad encyclopedic memory:** An LLM solves straightforward news clues and wordplay much faster than a casual reader, especially with revealed crossing letters.
- **No true intuition or frustration:** It never hits a mental block or skips strategically the way humans do, and it reads headlines literally rather than absorbing ambient news passively.
- **Lower sensitivity to clue enjoyment:** It treats dry and witty clues identically, whereas a human rewards cleverness and wordplay.
