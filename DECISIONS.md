# DECISIONS.md

One entry per important decision: what we chose, why, and what we rejected.
D1–D9 were made while planning and building the first version (14 Dec 2026). Add your own
entries below as you work, with the date and who decided.

## D1. Rule-based baseline before the LLM
- **Decision:** a pure rule-based detector (`qsqa/detector.py`) runs first and works without any API key.
- **Why:** it gives the eval a baseline to compare against, and the app still works if the API fails during the demo.
- **Rejected:** LLM only (no comparison, no offline mode).

## D2. Word-level tokens with offsets; LLM answers by token index
- **Decision:** the LLM sees `index: word` lines and answers with the token index, not character spans.
- **Why:** models are bad at counting characters; an index is easy to validate and maps back to exact offsets.
- **Rejected:** asking the LLM to rewrite the whole text and diffing it (it also changes grammar and punctuation).

## D3. Validate and limit LLM suggestions
- **Decision:** drop suggestions that do not change the word, contain a space, point to a missing token, or change the word length by more than 1 letter.
- **Why:** OCR character errors keep word length; anything else is the model rewriting text.
- **Trade-off:** a real OCR error that merges or splits words cannot be fixed (out of scope, see PLAN.md).

## D4. Lexicon tools for the LLM (`lookup_word`, `kazakh_variants`)
- **Decision:** the LLM can query our lexicon through tool calls.
- **Why:** grounds suggestions in real Kazakh word forms; this is the "tool use" part of the AI feature.
- **Fallback:** if a model rejects the `tools` parameter, the call is retried without tools (`QSQA_LLM_USE_TOOLS=0` turns them off).

## D5. Hybrid merge rule
- **Decision:** in hybrid mode the LLM's corrections win; a baseline finding the LLM did not mention is kept only if its confidence is ≥ 0.9 (mixed-script and digit cases).
- **Why:** those cases are near-certain OCR errors, while lexicon-based guesses can be wrong in context.
- **To check:** compare with "keep all baseline findings" on the dev split.

## D6. Any OpenAI-compatible API, OpenRouter by default
- **Decision:** the LLM client uses the `openai` package with a configurable base URL and model. The plan mentioned the Claude API; we made the provider configurable instead.
- **Why:** team members can use a free OpenRouter model, OpenAI, or a local Ollama server without code changes.

## D7. Eval data from the UD Kazakh treebank, held out from the lexicon
- **Decision:** 200 eval sentences come from UD_Kazakh-KTB (CC BY-SA 4.0). They are removed from the treebank part of the lexicon. The rest of the lexicon comes from the FrequencyWords Kazakh list (MIT). The plan said "e.g. Wikipedia"; the treebank was chosen because its text is already human-checked and has a clear licence.
- **Why:** if the test words were all in the lexicon, the baseline score would be unfairly high.

## D8. Kazakh-letter errors flatten the whole word half of the time
- **Decision:** the injector replaces all Kazakh letters of a word with probability 0.5 (otherwise one letter).
- **Why:** OCR without Kazakh support usually misreads every Kazakh letter in a word, not just one. With one-letter errors only, the task was easier than reality.

## D9. Word-level metrics
- **Decision:** precision/recall are counted per word, not per character.
- **Why:** all injected errors keep length, so noisy and clean texts have aligned tokens; this makes the metrics simple to compute and explain.

---

<!-- Template for new entries:
## D10. <short title>  (YYYY-MM-DD, <name>)
- **Decision:**
- **Why:**
- **Rejected / alternatives:**
- **Evidence:** (eval numbers, test, link to agent log)
-->

## D10. Regression test for Latin letters inside Kazakh words (20 Dec 2026, Asylzhan)
- **Decision:** added `test_latin_a_inside_kazakh_word_is_detected`, which checks that "қaзақ" (Latin "a") is flagged as `mixed_script` and fixed to "қазақ".
- **Why:** mixed-script errors are the detector's most reliable rule; a test protects it from being broken by later changes.
- **Rejected:** testing many letters in one test (harder to see which letter failed). Other look-alikes ("o", "e") are left for a future test.

## D11. Keep the lexicon as it is for v1.0 (20 Dec 2026, Asylzhan)
- **Decision:** we do not grow the 7.3k-word lexicon before submission; instead we document its gaps in REFLECTION.md.
- **Why:** most missed Kazakh-letter errors (ортага, кылмай, кару) happen because the correct word is not in the lexicon. Adding words now would change the eval numbers late and risk new bugs.
- **Trade-off:** baseline recall on Kazakh-letter errors stays at 0.83; the LLM/hybrid mode is meant to cover that gap.
