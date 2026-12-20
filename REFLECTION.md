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

## Detector error analysis (Asylzhan, Member A)

Examples from `eval/results/test_baseline.json` (test split) where the rule-based detector was wrong.

| # | Noisy word | Correct | Detector gave | Why it failed |
| --- | --- | --- | --- | --- |
| 1 | ортага | ортаға | nothing | Neither form is in the lexicon, so the detector has no correct word to suggest and stays silent. |
| 2 | кылмай | қылмай | nothing | Same: the correct form is not in the lexicon. |
| 3 | кару | қару | nothing | Same: the correct form is not in the lexicon. |
| 4 | сурайды | сұрайды | nothing | Same: the correct form is not in the lexicon. |
| 5 | басын | басың | nothing | "басын" is a real Kazakh word and is in the lexicon, so the detector thinks it is correct. Only context can tell. |
| 6 | Жауыннан | Жауыңнан | nothing | Same: "жауыннан" is a real word in the lexicon. |
| 7 | 0йлаймын | ойлаймын | Ойлаймын | The digit 0 is mapped to a capital "О", so the case is wrong. |
| 8 | создiн | сөздің | создін | The Latin "i" was fixed, but "ө" and "ң" were not, because "сөздің" is not in the lexicon. |

**Pattern:** the detector always catches Latin look-alike letters (бiз, тұрғaн, Aзамат) and digits (6үлінер). It misses Russian letters used instead of Kazakh ones (г/ғ, к/қ, н/ң, у/ұ) when the correct word is missing from the lexicon, or when the wrong word is also a real word.

**What I learned:** A simple rule (Latin look-alike → Cyrillic) is very reliable, but rules cannot understand meaning. "басын" and "басың" are both real words, so only context can decide.
**What I would improve:** Use a bigger Kazakh word list, so the detector can suggest more correct forms.