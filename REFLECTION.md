# REFLECTION.md

_To be written by the team at the end of the project. Each member writes their own section in
their own words; these are honest notes, not marketing. Delete the guiding questions when done._

## 1. Results in one paragraph
- What do the final eval numbers say? (Paste the table from `eval/run_eval.py --system all`, name the exact model.)
- Did the LLM beat the baseline? On which error types, and at what cost (latency, tokens)?

## 2. Failure analysis (10–15 cases)
Look at `eval/results/test_hybrid.json` → `examples`. For each case: the noisy word, the gold word, what the system did, and why you think it failed.

| # | Noisy | Gold | System output | Why it failed |
| --- | --- | --- | --- | --- |
| 1 | | | | |

## 3. Limitations
- Synthetic vs real OCR errors (did you test any real OCR text? what was different?)
- Lexicon size, proper names, free-model instability, ...

## 4. Working with the AI coding agent
- Which tasks did the agent do well? Where did it go wrong, and how did you notice?
- What did you have to change by hand? Point to entries in `agent-logs/`.
- What would you do differently next time?

## 5. Individual sections

### Member A — Detector + data
_What I built, what I learned, what I would improve._

### Member B — LLM + evaluation

### Member C — UI + export + docs
