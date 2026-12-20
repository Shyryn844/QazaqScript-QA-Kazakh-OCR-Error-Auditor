# Session 03 — Pipeline merge test

- **Date:** 2026-12-20
- **Member:** Balnur (Member B)
- **Tool / model:** Copilot SDK in VS Code
- **Goal of the session:** Explain hybrid merge behavior and test overlapping baseline/LLM findings without an API call.

## Prompts I gave (main ones, copied as written)
1. Explain how merge in qsqa/pipeline.py combines baseline and LLM issues. Then add a pytest test in tests/ that checks the case when baseline and LLM find the same error. Do not call the real API.

## What the agent did
- Files changed:
  - `tests/test_llm_corrector.py`
  - `agent-logs/03-copilot-pipeline-merge-test.md`
- Commands it ran (tests, eval):
  - `pytest -q tests/test_llm_corrector.py`
  - `pytest`

## What went wrong / what I corrected
- None.

## Result
- Tests: pass
- Eval numbers before → after (if relevant): not run
- Commit(s): none

## What I learned
- `merge()` indexes LLM issues by token index, so an LLM issue wins for the same token even if baseline confidence is 1.0.

## My review (Balnur)
- **What the agent explained:** In `merge`, if baseline and LLM flag the same token, the LLM issue wins. Baseline issues are added only when the LLM has nothing for that token and baseline confidence is at least 0.9.
- **What it added:** `test_hybrid_merge_prefers_llm_when_both_find_same_error`, which calls `merge()` directly with mocked issues. No real API call. Full `pytest`: 33 passed.
- **Do I agree?** Yes. The test is small, checks only the merge rule and does not use the API key.
- **What I would test next:** the case when the LLM finds nothing and the baseline confidence is below 0.9, so the baseline issue should be dropped.
