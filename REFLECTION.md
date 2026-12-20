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
