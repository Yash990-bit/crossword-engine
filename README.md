# Crossword Engine That Learns

An autonomous two-agent AI system that turns a day's real news into a valid **9×9 connected crossword (8 words)** and **self-improves across 5 rounds** using gameplay feedback from 3 fixed player personas — with zero manual edits between rounds.

**Live Demo:** [crossword-engine-oorh.vercel.app](https://crossword-engine-oorh.vercel.app/) &nbsp;|&nbsp; **Validator:** `9/9 PASS` &nbsp;|&nbsp; **Guardian URLs:** `24/24 HTTP 200` &nbsp;|&nbsp; **Tests:** `140+ passing`

---

## How It Works

```text
The Guardian API (39 balanced articles/day: 13 sports · 13 entertainment · 13 current affairs)
        │
        ▼
Creator Agent (Gemini + verbatim quote grounding + distressing-content filter)
        │                                             ▲
        ▼                                             │
Deterministic 9×9 Grid Engine (Backtracking CSP)      │
        │                                             │
        ▼                                             │
Strict Isolation Boundary (No answer key · Topic-filtered news)
        │                                             │
        ▼                                             │
3 Fixed Player Personas (Sports: 3 · Ent: 4 · CA: 6 consecutive misses)
        │                                             │
        ▼                                             │
Evaluator + LearningController + Lesson Extractor ────┘
        │
        ▼
logs/improvement_log.jsonl  ·  policies/creator_policy.json  ·  submission/
```

## Key Engineering Choices

- **Grounded news only:** Fetches exact-date articles via The Guardian Open Platform (`from-date`/`to-date`) across 3 balanced topic buckets. Every answer and verbatim `evidence_quote` is verified against the source article. Distressing stories (crime victims, deaths, violence) are filtered out.
- **No LLM for grid layout:** A deterministic backtracking CSP solver (`crossword/backtracking.py`) handles crossing letters, reading-order numbering (`1A`/`1D`), white-cell & word-graph connectivity, and accidental-entry prevention — scoring up to 5 valid grids to pick the best mix.
- **Strict player isolation:** Players never see the answer key. They receive only an allowlisted `PlayerPuzzleView` (`#`, `_`, revealed crossing letters, clue, word length, past wrong guesses) and topic-filtered articles (full text for their specialty, headlines for everything else).
- **Hybrid self-improvement:** After every round, `LearningController` adjusts difficulty parameters (`word_familiarity`, `clue_directness`, `clue_specificity`) **and** `lesson_extractor.py` saves concrete, word-specific lessons (last 6 most recent) into `policies/creator_policy.json`, injected directly into the next round's prompt.
- **API errors never count as misses:** Rate limits (HTTP 429) retry with exponential backoff or stop the round cleanly instead of polluting gameplay scores.

---

## Results (`gemini-3.1-flash-lite`)

### 5 Automatic Training Rounds (`revision 0 → 5`)

| Round | Date | Sports | Ent. | CA | Difficulty Param | Key Lesson Learned |
|---|---|---:|---:|---:|---|---|
| R1 | 2026-12-23 | 7/8 | 8/8 | 7/8 | `0.50 → 0.42` | Increase difficulty of sports & CA clues; use nuanced vocabulary. |
| R2 | 2026-12-24 | 7/8 | 7/8 | 6/8 | `0.42 → 0.38` | Reduce sports specificity (`VILLA`); make `CUSTARD` more accessible. |
| R3 | 2026-12-25 | 8/8 | 6/8 | 3/8 | `0.38` (mixed) | Broaden niche CA clues; clearer synonyms for non-specialists. |
| R4 | 2026-12-26 | 8/8 | 8/8 | 8/8 | `0.38 → 0.30` | Use more abstract/wordplay clues and 2–3 harder terms. |
| R5 | 2026-12-27 | 2/8 | 7/8 | 2/8 | `0.30` (mixed) | Replace archaic words (`BUNKUM`); balance accessibility across personas. |

### 3 Final Unseen-Date Puzzles (Frozen `rev 5` Policy)

| File | Date | Sports | Ent. | CA | `check_puzzle.py` | Guardian URLs |
|---|---|---:|---:|---:|---|---|
| `submission/puzzles/final-1.json` | 2026-12-30 | 8/8 | 7/8 | 6/8 | `PASS` | `8/8 HTTP 200` |
| `submission/puzzles/final-2.json` | 2026-12-31 | 8/8 | 8/8 | 8/8 | `PASS` | `8/8 HTTP 200` |
| `submission/puzzles/final-3.json` | 2027-01-01 | 8/8 | 8/8 | 8/8 | `PASS` | `8/8 HTTP 200` |

> **Honest note:** Against a strong LLM player with retries and revealed crossing letters, training eliminated `too_hard` failures (`2/9 → 0/9` vs untrained baseline) and self-corrected difficulty (`0.50 → 0.30`), though clean, surname-free words still skew easy (`6–8/8`). Full analysis and the player measurement bug story are in [`submission/ONE_PAGE_WRITEUP.md`](submission/ONE_PAGE_WRITEUP.md).

---

## Quickstart

### 1. Install
```bash
git clone https://github.com/Yash990-bit/crossword-engine.git
cd crossword-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Run Interactive Web UI (Zero Extra Dependencies)
```bash
.venv/bin/python -m ui.server
```
Open `http://127.0.0.1:8765` to:
- **Play** any final/training crossword with keyboard navigation & Guardian source links.
- **Replay** each persona turn-by-turn with live miss streaks and revealed crossings.
- **Inspect** the 5-round self-improvement chart and learned policy lessons.

*(Or visit the live hosted version: [crossword-engine-oorh.vercel.app](https://crossword-engine-oorh.vercel.app/))*

### 3. Run the Agent (Live News + LLM)
```bash
export GUARDIAN_API_KEY="your_guardian_api_key"
export GEMINI_API_KEY="your_gemini_api_key"

# Single-day balanced news check
.venv/bin/python -m news.cli collect --date 2027-01-01 --dry-run

# Full 5-round automatic training (one command, supports --resume)
.venv/bin/python -m orchestration.train --config config/training.json

# Final 3 unseen-date puzzles (frozen policy)
.venv/bin/python -m orchestration.final_evaluation --config config/final_evaluation.json
```

### 4. Validate & Test
```bash
# Official dubdub validator on all final puzzles
.venv/bin/python check_puzzle.py \
  submission/puzzles/final-1.json \
  submission/puzzles/final-2.json \
  submission/puzzles/final-3.json

# UI verification suite (50 tests) & full test suite
.venv/bin/python -m pytest -v tests/test_ui_50_cases.py
.venv/bin/python -m pytest -q
```

---

## Repository Map

```text
news/            Guardian API client, balanced topic fetching, date verification
agents/          Creator, grounding, content filter, Player personas, strict isolation
crossword/       Deterministic 9×9 CSP backtracking solver, numbering, connectivity
evaluation/      Difficulty evaluator & wrapper around check_puzzle.py
learning/        LearningController, LLM lesson extractor, policy store, JSONL logger
orchestration/   One-command 5-round training, resume state, final evaluation
ui/              Playable web UI, persona replay, learning chart (Vercel & Render ready)
submission/      final-1..3.json, improvement_log.jsonl, training_report.md, ONE_PAGE_WRITEUP.md
tests/           Unit, integration, isolation, determinism, and 50 UI verification tests
```

## Credits
- `check_puzzle.py` and `sample_puzzle.json` are the original starter/validator files provided by **dubdub** for the AI Engineer Intern assignment (kept unmodified).
- Daily news articles fetched via [The Guardian Open Platform](https://open-platform.theguardian.com/).
