## D10. Regression test for Latin letters inside Kazakh words (20 Dec 2026, Asylzhan)
- **Decision:** added `test_latin_a_inside_kazakh_word_is_detected`, which checks that "қaзақ" (Latin "a") is flagged as `mixed_script` and fixed to "қазақ".
- **Why:** mixed-script errors are the detector's most reliable rule; a test protects it from being broken by later changes.
- **Rejected:** testing many letters in one test (harder to see which letter failed). Other look-alikes ("o", "e") are left for a future test.

## D11. Keep the lexicon as it is for v1.0 (20 Dec 2026, Asylzhan)
- **Decision:** we do not grow the 7.3k-word lexicon before submission; instead we document its gaps in REFLECTION.md.
- **Why:** most missed Kazakh-letter errors (ортага, кылмай, кару) happen because the correct word is not in the lexicon. Adding words now would change the eval numbers late and risk new bugs.
- **Trade-off:** baseline recall on Kazakh-letter errors stays at 0.83; the LLM/hybrid mode is meant to cover that gap.