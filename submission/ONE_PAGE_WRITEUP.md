# Crossword Engine That Learns — One-Page Technical Writeup

**Author:** Yash Raghubanshi | **Repo:** `https://github.com/Yash990-bit/crossword-engine` | **Submission Date:** 2027-01-02

## 1. Key Architectural Choices
- **Real, date-verified news (Guardian Open Platform):** `GuardianProvider` fetches three balanced topic buckets separately (`sport|football`, `film|music|culture|tv-and-radio`, `politics|business|technology|world`) for each exact `news_date` (`39` articles/day, typically `13/13/13`). A deterministic filter (`agents/content_filter.py`) skips distressing stories (crime victims, deaths, violence) to keep puzzles enjoyable.
- **Grounded extraction with iterative retry:** The Creator (`agents/creator.py`) extracts candidates using Gemini, keeps verified words across up to 4 extraction rounds (targeting 24 candidates, at most 1 word per article), and checks every answer and verbatim `evidence_quote` against source text (`agents/grounding.py`).
- **Deterministic 9×9 CSP Grid Engine:** No LLM touches grid layout. `crossword/backtracking.py` uses center-ordered seeds, exact partial-state memoization (`visited_states`), lossless `ref_counts` backtracking, reading-order numbering (`1A`, `1D`), white-cell and word-graph BFS connectivity, and accidental-entry validation. It scores multiple valid grids (`max_solutions=5`) to select the best mix of word quality, topics, and crossings.
- **Strict player isolation:** The Player (`agents/player_session.py`) never sees the answer key. It receives only an allowlisted `PlayerPuzzleView` (`#` and `_` with revealed crossing letters only) and `PersonaNewsContext` (full text only for permitted topics; headlines otherwise). The 3 personas and miss limits (`sports_fan=3`, `entertainment_fan=4`, `current_affairs_fan=6`) remain fixed with zero cross-puzzle memory.

## 2. What I Rejected
- **LLM-generated grids:** Too unreliable for strict crossing, numbering, connectivity, and accidental-entry rules.
- **Numeric-only learning (`0.50 → 0.54`):** Early runs tweaked only scalar weights (`word_familiarity`, `clue_directness`, `clue_specificity`). Numbers alone did not tell the Creator *why* a word failed. I added Gemini-extracted, word-specific lessons stored in `CreatorPolicy.lessons` and injected into the next round's prompt.
- **Recording API errors as misses:** Early runs treated transient HTTP 429/schema errors as empty guesses, corrupting measurements.

## 3. Finding & Fixing a Measurement Bug
During audit, I found two bugs skewing player scores:
1. **No retries:** A player could never retry a wrong-guessed word, even after crossing letters were revealed, and was never shown its past wrong guesses or current pattern (e.g., `_A__E_`).
2. **Error masking:** Transient API errors risked counting as misses toward give-up limits.

Fixing both (allowing retries on unsolved words with `pattern` + `wrong_guesses_by_word`, counting each wrong guess as a miss, propagating `LLMError` instead of swallowing it, and adding HTTP 429 exponential backoff) made the scores trustworthy. Fixing a seed-placement cap in `crossword/backtracking.py` also resolved 9 previously failing tests (`138 passed, 0 failed`).

## 4. What the Creator Learned (5 Real Training Rounds)
| Round | Date | Scores (Sports / Ent / CA) | Difficulty Param | Key Lesson Saved to Policy |
|---|---|---|---|---|
| 1 | 2026-12-23 | 3 / 2 / 6 | `0.50 → 0.54` | Avoid obscure figures (`TORBITT`, `FITCHET`, `SETHI`, `KERR`). |
| 2 | 2026-12-24 | 0 / 4 / 2 | `0.54 → 0.62` | Simplify obscure sports (`TRIBES`) & current-affairs (`LADDERS`) clues. |
| 3 | 2026-12-25 | 1 / 5 / 1 | `0.62 → 0.66` | Avoid niche trivia (storms, Russian regions) & tactical shifts. |
| 4 | 2026-12-26 | **5 / 6 / 6** | `0.66` (on target) | Refine `CHASE` (wrong guesses: `STEEPLE`, `HURDLE`); brighten cinema clues. |
| 5 | 2026-12-27 | 8 / 8 / 8 | `0.66 → 0.58` | All solved with no misses — dial difficulty back up slightly. |

*Note:* `gemini-flash-lite-latest` hit sustained HTTP 429 quota exhaustion during Round 5; Round 5 and final evaluation completed on `gemini-3.1-flash-lite` (HTTP 200).

## 5. Did It Improve? (Honest Untrained vs Trained Comparison)
Both creators ran on the **same 3 unseen Guardian dates** (`2026-12-30`, `2026-12-31`, `2027-01-01`), same model (`gemini-3.1-flash-lite`), and same fixed player (9 plays each):

| Date | Untrained (rev 0, no lessons) | Trained (rev 5, 10 lessons) |
|---|---|---|
| 2026-12-30 | 7 / 8 / 8 (0/3 on target) | 7 / 7 / 8 (0/3 on target) |
| 2026-12-31 | 5 / 4 / 3 (1/3 on target) | **6 / 7 / 6** (2/3 on target) |
| 2027-01-01 | 8 / 8 / 8 (0/3 on target) | 8 / 8 / 8 (0/3 on target) |
| **Summary** | **1/9 on target**, 2/9 too hard, 6/9 too easy (mean `6.56`) | **2/9 on target**, 0/9 too hard, 7/9 too easy (mean `7.22`) |

**Honest takeaway:** Training eliminated `too_hard` failures (`2/9 → 0/9`) and doubled on-target plays (`1/9 → 2/9`), and the Round 5 self-correction caught the overshoot (`0.66 → 0.58`). However, with the retry-enabled player and `gemini-3.1-flash-lite`, **both** creators still skew too easy (`6–8/8`). All 3 final puzzles (`final-1.json`, `final-2.json`, `final-3.json`) pass `check_puzzle.py` and use real Guardian URLs with zero obscure surnames.

## 6. Where the Simulated Player Differs from a Real Human
- **Broad encyclopedic memory:** An LLM solves straightforward wordplay and trivia much faster than a casual reader, especially with revealed crossing letters.
- **No true intuition or frustration:** It never gets "stuck on a mental block" or skips around strategically the way humans do, and it reads headlines literally rather than absorbing ambient news passively.
- **Lower sensitivity to clue enjoyment:** It treats dry and witty clues identically, whereas a human rewards cleverness and wordplay.
