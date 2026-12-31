# Step 1: Assignment Audit & Baseline Analysis

## 1. Workspace & Reference File Inspection

**Workspace path:** `/Users/yashraghubanshi/Desktop/crossword-engine`  
**Inspection result:** The workspace directory is currently empty (`0` files).

### Reference File Status
| Expected File | Status | Impact & Handling |
|---|---|---|
| `dubdub AI intern assignment - crossword engine.pdf` | **Missing** | Cannot inspect PDF screenshots, tables, or embedded examples directly. Using the explicit requirements in the Step 1 prompt as the authoritative baseline. |
| `check_puzzle.py` | **Missing** | Cannot inspect exact validator implementation or run it against `sample_puzzle.json`. Our design will implement a compatible internal validator covering all documented rules, and remain ready to integrate `check_puzzle.py` as soon as it is provided. |
| `sample_puzzle.json` | **Missing** | Cannot inspect exact JSON field types/formatting from the sample. Schema design is derived from the documented field list in the prompt. |

---

## 2. Complete Assignment Breakdown

**Title:** *"Build a crossword engine that learns"*

The system consists of **two agents** and an **automatic self-improvement mechanism** evaluated across **5 training rounds** (different news dates) and **3 final held-out evaluation puzzles**.

### Agent 1: Self-Improving Crossword Creator
- **Input:** One day's real, verifiable news (`news_date`) + persistent creator policy.
- **Output:** A structurally valid 9×9 crossword puzzle JSON with exactly 8 words.
- **Hard Constraints:**
  - Grid size: exactly `9 × 9`.
  - Word count: exactly `8` words per puzzle.
  - Connectivity: all 8 words must be connected through the crossword grid (single connected component of white cells).
  - Grounding: every answer and clue must originate from and be grounded in that day's news.
  - Verifiability: each answer must have a supporting news source with a valid URL and `published_date == news_date`.
  - Answer format: uppercase English letters `A–Z` only, minimum length `3` letters, no duplicate answers, appropriate for crossword construction.
  - Structural validity: valid Across/Down placements, matching letters at crossing cells, standard crossword numbering, valid word boundaries, no accidental extra words.

### Agent 2: Player Agent (Fixed)
Simulates **three fixed personas** playing the **same puzzle**:
1. **`sports_fan`**: Full articles for `cricket`, `football`, and other `sports`; headlines only for all other topics. Gives up after **3** consecutive incorrect attempts.
2. **`entertainment_fan`**: Full articles for `films`, `music`, and `celebrities`; headlines only for all other topics. Gives up after **4** consecutive incorrect attempts.
3. **`current_affairs_fan`**: Full articles for `politics`, `business`, and `technology`; headlines only for all other topics. Gives up after **6** consecutive incorrect attempts.

- **Mandatory Player Rules:**
  - No memory between puzzles; personas never change between rounds.
  - Never receives the answer key.
  - Empty guesses count as misses.
  - Consecutive misses are tracked; a correct guess resets the consecutive-miss streak to `0`.
  - Stops immediately when the consecutive-miss limit is reached (`gave_up = true`).
- **Target Difficulty:** Each persona should solve **5 or 6 out of 8 words** (`0–4`: too hard, `5–6`: target, `7–8`: too easy).

### Self-Improvement Requirement
- **5 training rounds**, each on a different `news_date`, executed via a **single command** with **zero manual intervention**.
- After each round, the creator automatically:
  1. Reads how each persona played.
  2. Analyzes performance (solved count, misses, topic/clue failure patterns).
  3. Determines what to change.
  4. Updates its own persistent generation policy/parameters.
  5. Generates the next puzzle using the updated policy.
- **Critical distinction:** Logging is not learning. Gameplay feedback must alter actual creator parameters (e.g., topic weights, word familiarity/length targets, clue directness/hinting, difficulty calibration). The player agent must remain fixed.

---

## 3. `check_puzzle.py` & `sample_puzzle.json` Audit

Because `check_puzzle.py` and `sample_puzzle.json` are missing from the workspace, we cannot inspect their exact code or run `check_puzzle.py` yet.

### Expected Validator Contract (from Prompt Specification)
The external validator is expected to check:
- `9 × 9` grid dimensions and valid grid characters (e.g., `A–Z` and black square marker such as `#` or `.`).
- Exactly `8` words, unique word IDs, no duplicate answers.
- Across/Down word extraction, standard crossword numbering, 1-based `(row, col)` coordinates, direction, and grid-to-JSON consistency.
- Connected white cells (single connected component).
- Valid ISO `news_date`, answer length `>= 3`, topic restrictions, clue-answer leakage check.
- Source URL validity and `published_date == news_date`.
- Exactly 3 persona records (`sports_fan`, `entertainment_fan`, `current_affairs_fan`), valid attempted word IDs, consecutive-miss limits, `gave_up` consistency, and unique `words_solved` count.

### Known Validator Blind Spots (Our System Must Enforce Separately)
1. **Live URL & Content Verification:** A structural validator typically checks URL format, not whether the URL resolves (HTTP 200) or actually contains the answer/clue facts.
2. **Factual Clue Grounding:** Cannot verify that a clue is factually accurate against the source article.
3. **Persona Information Isolation:** Cannot prove from the output JSON alone that the player agent never saw the answer key or unauthorized full articles.
4. **Target Difficulty (5–6 solved):** Structural validators check schema/rules, not whether the 5–6 target was achieved.
5. **Genuine Learning:** Cannot verify that creator parameters actually updated between rounds.

---

## 4. Wikipedia Crossword Concepts (`https://en.wikipedia.org/wiki/Crossword`)

- **Grid & Entries:** White squares hold letters; black (shaded) squares separate entries. An **Across** entry runs left-to-right bounded by grid edges or black squares; a **Down** entry runs top-to-bottom bounded by grid edges or black squares.
- **Standard Numbering:** Scan the grid in reading order (top-to-bottom by row, left-to-right by column). A white square receives the next sequential number (`1, 2, 3, ...`) if and only if it starts an Across entry, a Down entry, or both.
- **Intersections:** Every crossing square must contain the same letter for both the Across and Down entries.
- **Minimum Length & Connectivity:** Standard American-style crosswords require words of at least 3 letters and a fully connected white-square graph. (Note: 180-degree rotational symmetry is traditional in published crosswords, though for an 8-word 9×9 news puzzle, strict connectivity and valid boundaries take priority over forced symmetry unless achievable.)

---

## 5. Hidden / Unstated Engineering Challenges

1. **Accidental Extra Words:** Placing 8 words on a 9×9 grid can inadvertently form adjacent 2+ letter sequences (e.g., two parallel Across words touching vertically) that create invalid/unlisted Down entries. The grid engine must forbid adjacent parallel words unless they form a valid, intended crossing word.
2. **Topic vs. Persona Asymmetry:** `sports_fan` gives up after 3 misses, while `current_affairs_fan` tolerates 6 misses. If a puzzle has too many niche politics words, `sports_fan` will fail early; if too many sports words, `current_affairs_fan` may still solve via headlines or fail if clues are too obscure. Balancing topic distribution and clue directness per topic is essential.
3. **News Date & Paywall/Scraping Reality:** Many major news sites block scraping or omit clean `published_date` metadata. RSS feeds + reliable APIs with explicit publication timestamps and full-text availability are required.
4. **LLM Determinism vs. Grid Constraints:** LLMs are poor at 2D spatial/letter-intersection constraints. Grid construction must be 100% deterministic (backtracking/CSP), while the LLM handles semantic tasks (entity extraction, clue writing, guessing).
