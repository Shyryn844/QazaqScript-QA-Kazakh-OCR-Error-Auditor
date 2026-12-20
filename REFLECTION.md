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

**What went well.** The review flow is simple: paste or upload text (or "Load sample"), press Analyze, and every likely error is highlighted in the text with its suggestion, confidence and reason. For each issue the user chooses Accept / Reject / Edit, and the corrected text updates at once. Bulk buttons ("Accept all", "Accept all with confidence >= 0.9", "Reset") save time on long texts. Export gives .txt, JSON and CSV, so the decisions can be checked later.

**What was hard.** Streamlit re-runs the whole script on every click, so decisions had to be kept in `st.session_state`. The bulk buttons first did not change the radio buttons, because the radios kept their old value; we had to update the widget state too. Another risk was text offsets: when a fix changes the word length, later positions move, so `apply_decisions()` applies changes from the end of the text.

**What I would improve.** Keyboard shortcuts for fast review, showing the LLM's explanation next to each issue, and saving a review session to continue later.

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
## LLM and evaluation (Balnur, Member B)

**Results:** on the first 5 test sentences (`--limit 5`, model `openrouter/free`, tools off) baseline got F1 1.000, hybrid 0.833 and LLM alone 0.727. Precision was 1.000 for all three, so the LLM never suggested a wrong fix; it just missed some errors (recall 0.571).

**Why hybrid beats LLM alone:** `merge()` keeps baseline findings with confidence ≥ 0.9 (Latin look-alikes, digits) when the LLM says nothing, so hybrid gets those for free.

**Limitations:** the free OpenRouter tier allows only 50 requests a day, so we could not run all 150 sentences. `openrouter/free` can pick a different model each time, so numbers may change between runs. The free model was slow (several minutes for 5 sentences), and one run was lost because the terminal was closed before it finished.

**What I learned:** an LLM is not automatically better than simple rules. On these sentences the rules were already perfect, and the LLM was careful (no wrong fixes) but missed errors. Validating the model's JSON answer and limiting word-length changes was important, otherwise the model could rewrite the text.

**What I would improve:** run the full 150-sentence test with one fixed model (not `openrouter/free`) so the numbers are stable, and compare tools on vs off. I would also save the LLM results after each sentence, so a closed terminal does not lose the whole run.
