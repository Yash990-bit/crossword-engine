# Technical Decisions & Trade-offs

## 1. Technology Stack

| Area | Recommended Choice | Why Needed | Rejected Alternatives | Limitations |
|---|---|---|---|---|
| **Language** | Python 3.11+ | Standard for AI/LLM orchestration, rich typing, fast prototyping, compatible with `check_puzzle.py`. | Node.js / Go | GIL (not an issue for I/O-bound LLM/HTTP calls). |
| **LLM & Structured Output** | OpenAI / Gemini API with JSON Schema / Pydantic structured outputs | Reliable entity extraction, clue generation, and persona guessing without brittle regex parsing. | LangChain / LangGraph | Unnecessary abstraction overhead for a 2-agent loop; direct SDK calls are simpler and easier to debug. |
| **Data Validation** | Pydantic v2 | Enforces strict types, grid dimensions, lengths, and JSON contract at boundaries. | Manual `dict` checks | Slight boilerplate, outweighed by safety. |
| **News Collection** | RSS feeds (e.g., BBC, Reuters, ESPN, Variety, TechCrunch) + `trafilatura` / `feedparser` (or NewsAPI/GNews if key provided) | Free, verifiable URLs, explicit publication dates, and clean headline vs. full-text separation. | Scraping arbitrary paywalled sites | Some RSS feeds truncate body text; requires fallback or filtering to accessible articles. |
| **Grid Generation** | Deterministic Backtracking + MRV (Minimum Remaining Values) heuristic | Guarantees 100% valid 9×9 grids, exact 8 words, connectivity, and zero accidental extra words. | LLM-based grid generation | LLMs frequently violate spatial/crossing constraints. |
| **Persistence** | JSON (`policies/creator_policy.json`) + JSONL (`logs/improvement_log.jsonl`) | Human-readable, git-friendly, zero infrastructure overhead. | PostgreSQL / Redis / Vector DB | Overkill for 5–8 rounds of single-puzzle state. |
| **Testing** | `pytest` | Industry standard, supports fixtures, parametrization, and mocking. | `unittest` | None. |

---

## 2. Key Algorithmic & Design Decisions

### Grid Generation: Backtracking with MRV & Connectivity Pruning
- **Why:** With 8 words on a 9×9 grid, the search space is small enough that a well-pruned backtracking solver finds a valid, connected layout in milliseconds.
- **Rules enforced during placement:**
  1. First word placed near center; subsequent words must intersect at least one existing word at a matching letter.
  2. No parallel adjacent letters that form unintended 2+ letter sequences.
  3. Words bounded by `#` or grid edges.
  4. Final check verifies single connected component and exact 8-word count.

### Self-Improvement: Parameterized Policy Updates
- Instead of asking an LLM to "rewrite its own prompt freely" (which is noisy and hard to audit), the Creator Policy is a structured JSON object containing:
  - `topic_weights` (e.g., `sports`, `entertainment`, `current_affairs`)
  - `target_word_length_range` and `familiarity_threshold`
  - `clue_directness` (e.g., `0.0` cryptic → `1.0` direct/factual)
- After each round, the Learning Controller applies deterministic + bounded updates based on each persona's `words_solved` vs. the `5–6` target.

---

## 3. Unresolved Decisions (Require Step 2+ Verification)
1. **Exact `check_puzzle.py` & `sample_puzzle.json`:** Must be placed in the workspace to verify exact field names (e.g., black square character `#` vs `.`, `words_solved` type).
2. **LLM Provider Credentials:** Need to confirm which LLM API key is available in the environment.
3. **News Date Availability:** Historical dates vs. recent dates—RSS feeds typically only retain recent days, so if training uses older dates, a news API or archived feed is needed.
