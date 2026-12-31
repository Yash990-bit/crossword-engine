# Step 7: Evaluation & Self-Improvement System

## 1. Architecture
- **`evaluation/evaluator.py`:** `evaluate_puzzle(puzzle)` validates 3 personas and 8 words, recalculates unique solved words, classifies each persona (`0–4` `too_hard`, `5–6` `on_target`, `7–8` `too_easy`), and builds 8 `WordDiagnostic`s (`solved_by_all`, `missed_by_one`, `missed_by_two`, `missed_by_all`).
- **`learning/controller.py`:** `LearningController.compute_update(evaluation, policy)` applies bounded deterministic updates to `CreatorPolicy.difficulty` (`+0.08` when all `too_hard`, `-0.08` when all `too_easy`, `±0.04` when `>=2` agree with `0` opposing, no-op when `all_on_target` or opposing `mixed`). Player personas and miss limits remain fixed.
- **`learning/policy_store.py`:** Atomic UTF-8 JSON persistence for `policies/creator_policy.json`.
- **`learning/improvement_log.py`:** Append-only `logs/improvement_log.jsonl` with duplicate `evaluation_id` protection and Markdown rendering.
- **`learning/cli.py`:** `.venv/bin/python -m learning.cli evaluate --puzzle ... [--dry-run]`.
