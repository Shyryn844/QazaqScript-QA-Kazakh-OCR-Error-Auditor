# Session 01 — Plan and first version of the code

- **Date:** 2026-12-14
- **Member:** Shine (requester)
- **Tool / model:** Claude Code (Claude Opus 5.5), in a Claude project thread
- **Goal of the session:** write PLAN.md before any code, then generate a complete first version
  of the project (package, UI, eval, tests, docs, Codespaces config) to upload to GitHub.

## Prompts given (as written)
1. "ағай доступ берген, тақырыбымыз QazaqScript QA — Kazakh OCR Error Auditor … Users can review and approve corrections before exporting the text."
   → The agent wrote the plan (architecture, eval design, team split, schedule, starter AGENTS.md) as a document.
2. "ағылшынша жаз" → the plan and AGENTS.md were rewritten in English.
3. "Для полного конечного продукта … напиши прям все нужные коды и файлы чтоб я его загрузила в гитхаб (типа READ.me и т д), можешь отправить как зипку. И с кодами как его открыть в codespace"
   → The agent built the full repo and delivered it as a zip.

## What the agent did
- Downloaded open data: UD_Kazakh-KTB treebank (CC BY-SA 4.0) and the FrequencyWords Kazakh list (MIT) via `scripts/build_data.py`; held 200 sentences out of the lexicon for eval.
- Wrote `qsqa/` (normalize, homoglyph tables, lexicon, detector, LLM corrector with tool loop and cache, pipeline, export, injector, metrics), `app.py`, `eval/make_dataset.py`, `eval/run_eval.py`.
- Wrote 31 pytest tests, including a fake LLM client and a Streamlit `AppTest` smoke test; ran them on Python 3.13 and in a fresh Python 3.11 venv installed only from `requirements.txt`.
- Added `.devcontainer/devcontainer.json` for Codespaces and a GitHub Actions workflow.

## What went wrong / what was corrected during the session
- **UI bug caught by a test:** "Accept all" changed the stored decisions, but the per-issue radio buttons kept their old value and overwrote it on the next rerun. The smoke test failed (`Бiздiң елде 6ала барды` came back unchanged). Fixed by updating the radio widgets' session state too.
- **Bug caught by the eval:** digits were always mapped to capital letters (`б0лды` → `бОлды`), so digit errors were found but fixed wrongly (fix rate 0.45 on test). Fixed: inside a lowercase word the digit becomes a lowercase letter (fix rate 0.91).
- **Dataset too easy:** the first injector changed only one Kazakh letter per word. Real OCR without Kazakh support usually flattens all of them, so half of Kazakh-letter errors now flatten the whole word (see DECISIONS.md D8).
- The GitHub API was not reachable from the agent's sandbox; data files were downloaded from raw.githubusercontent.com instead.

## Result
- Tests: 31 passed.
- Baseline eval on test (150 sentences): precision 1.000, recall 0.938, errors fixed 0.924, over-correction 0.000.
- **Not done in this session:** the LLM and hybrid modes were never run against a real model (the sandbox had no API key and could not reach LLM providers). Only the fake-client tests cover that code. The team must run `python eval/run_eval.py --split test --system all` with a real key and report those numbers.

## Notes for the team
- Each member should read their own module line by line, run it, and change or improve something in their own session, so they can explain it at the defense.
