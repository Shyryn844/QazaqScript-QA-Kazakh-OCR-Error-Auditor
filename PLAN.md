# QazaqScript QA — Plan

_Written on 14 December 2026, before any code. Changes made later are recorded in DECISIONS.md;
this file stays as the original plan._

## Goal and scope

QazaqScript QA finds likely errors in Kazakh OCR output, suggests context-aware corrections,
lets the user accept or reject each one, and exports clean text. The scope fits 4–5 working days.

**In scope (MVP):**

- Input: a `.txt` file or pasted text (we assume OCR output already exists; running OCR on images is optional).
- Error types: (1) Latin/Cyrillic homoglyph mix-ups (a/а, e/е, o/о, p/р, c/с, x/х, y/у, H/Н, K/К, B/В, M/М, T/Т),
  (2) Kazakh letters collapsed to Russian ones (ә→а, ғ→г, қ→к, ң→н, ө→о, ұ→у, ү→у, һ→h, і→i/1/l),
  (3) other character confusions (0/О, 3/З, 6/б).
- Baseline: rule-based detector (charset checks + lexicon).
- AI part: LLM context-aware corrector (structured JSON output, tool use for lexicon lookup).
- Streamlit review UI: Accept / Reject / Edit per suggestion.
- Export: `.txt` plus a change log in `.csv`/`.json`.
- Eval: synthetic test set, baseline vs LLM comparison.

**Out of scope:** training our own OCR model, PDF/image layout handling, transliteration to the
Latin alphabet, deployment (the demo runs locally / in Codespaces).

## Architecture

Five-step pipeline; each step is a separate Python module, so each member can explain their own module.

1. **Normalize** (`qsqa/normalize.py`): Unicode NFC, whitespace cleanup, tokenization with character offsets.
2. **Detect — baseline** (`qsqa/detector.py`): rule-based, no LLM.
    - Mixed-script check: a word mixing Latin and Cyrillic letters is flagged.
    - Homoglyph map: if swapping Latin letters to Cyrillic yields a lexicon word, a correction is suggested.
    - Kazakh-letter check: if a word is not in the lexicon but restoring а→ә, г→ғ, к→қ, н→ң, о→ө, у→ұ/ү
      gives a lexicon word, it becomes a candidate.
    - Output: a list of `Issue(start, end, original, candidates[], rule, confidence)`.
3. **Correct — LLM** (`qsqa/llm_corrector.py`): sends the sentence plus the baseline issues to the LLM,
   which returns JSON `{span, original, suggestion, reason, confidence}`. The LLM gets a `lookup_word(word)`
   tool so it does not invent words. It can also add errors the baseline missed.
4. **Review UI** (`app.py`, Streamlit): highlighted text; Accept / Reject / Edit per suggestion;
   toggle between Baseline-only and Baseline+LLM.
5. **Export** (`qsqa/export.py`): applies accepted corrections and writes `.txt`; every decision goes to a `.json`/`.csv` log.

| Component | Technology | Notes |
| --- | --- | --- |
| Language | Python 3.11+ | `pip` + `requirements.txt` |
| UI | Streamlit | single file, `streamlit run app.py` |
| LLM | Claude API or another provider | API key only via `.env`, never committed |
| Lexicon | Kazakh wordlist (frequency list from an open corpus) | `data/lexicon/` |
| Tests | pytest | unit tests for detector, export, injector |

If the LLM is unavailable, the UI keeps working in baseline mode. This is the safety net for the demo.

## Eval dataset and metrics

Eval question: how much better does the LLM corrector find and fix errors than the rule-based
baseline? Measured on 200 sentences with known synthetic errors.

1. Collect 200–300 sentences of clean Kazakh text from open sources. Record licence and source in `eval/data/SOURCES.md`.
2. Keep the clean sentences as gold.
3. Inject OCR-like errors with a fixed seed (`seed=42`): homoglyph swaps, Kazakh-letter loss, digit confusion;
   0–3 errors per sentence; about 20% of sentences stay clean (to measure false positives).
4. Save `noisy`, `clean`, `errors: [{start, end, wrong, right, type}]` per sentence.
5. Optional: 20–30 sentences of real OCR (printed, photographed, Tesseract `kaz`) with hand-written gold.

Split into `dev` (50 sentences, tuning) and `test` (150 sentences, final measurement only).

| Metric | What it measures |
| --- | --- |
| Detection precision | Share of flagged words that are real errors |
| Detection recall | Share of real errors that were found |
| F1 | Balance of precision and recall |
| Correction accuracy | Fix for a found error equals the gold word |
| Sentence exact match | Corrected sentence equals the clean one |
| Over-correction rate | Clean sentences that the system changed |

Also: results per error type, LLM latency and token use. Systems compared on the same test set:
(A) baseline only, (B) LLM only, (C) baseline + LLM. 10–15 failure cases analysed in REFLECTION.md.

## Team split

Each member fully owns one module: writes the code (with the agent), writes its tests, and
explains it at the defense. The shared interface is the `Issue` dataclass, agreed on day 1.

| Member | Owns | Explains at defense |
| --- | --- | --- |
| A — Detector + Data | Normalize, rule-based detector, homoglyph map, lexicon, error injector, dataset | How the baseline works, how the dataset was built |
| B — LLM + Eval | LLM corrector, prompt, tools, JSON validation, eval runner, metrics | The AI part, eval results, baseline vs LLM |
| C — UI + Export + Docs | Streamlit review UI, export, README, demo video | User flow, accept/reject logic, export |

If the team is two people: A also takes the UI, B also takes export and the README.
Each member adds at least one session to `agent-logs/` and commits their own module.

## Day-by-day schedule

| Day | A — Detector + Data | B — LLM + Eval | C — UI + Export + Docs | End-of-day result |
| --- | --- | --- | --- | --- |
| 1 (14 Dec) | Homoglyph map, Kazakh wordlist | LLM API access, prompt v0 | Repo, README skeleton, `.env.example`, Streamlit skeleton | PLAN.md + AGENTS.md committed; `Issue` agreed |
| 2 (15 Dec) | Detector v1 + tests; injector v1 | `llm_corrector.py`: JSON + tool | Text input, highlights (mock issues) | Baseline runs; dataset v1 |
| 3 (16 Dec) | Dataset dev/test; real OCR sample | Eval runner + metrics | Accept/Reject/Edit, export | End-to-end flow works |
| 4 (17 Dec) | Improve detector from eval errors | Tune prompt on dev, A/B/C eval on test | UI polish, fallback, export tests | Eval table in README; tests green |
| 5 (18 Dec) | DECISIONS.md, REFLECTION.md | REFLECTION.md: error analysis | Demo video, clean-machine check | All required files; rehearsal |

Buffer: if 1–2 days behind, cut first the real OCR set, then UI polish. Eval and demo are never cut.

## Risks

| Risk | Mitigation |
| --- | --- |
| LLM invents words or changes correct ones | lexicon tool, length check, over-correction metric, human approval |
| Lexicon incomplete | full word forms in the list; rules only suggest known words |
| Synthetic errors differ from real OCR | small real OCR set; limitation stated in REFLECTION.md |
| Internet/API fails during demo | baseline mode, cached LLM answers, backup video |
| Running out of time | buffer cut order above; main works every day |
