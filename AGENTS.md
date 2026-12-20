# AGENTS.md — QazaqScript QA

Instructions for AI coding agents (Claude Code, Codex, Cursor, ...) working in this repo.

## Project
Kazakh OCR error auditor. Detects Latin/Cyrillic homoglyphs and lost Kazakh letters
(ә ғ қ ң ө ұ ү һ і), suggests corrections, the user reviews them in Streamlit, then exports text.
See PLAN.md for scope and DECISIONS.md for decisions already made.

## Stack
- Python 3.11+, Streamlit, pytest, `openai` client for any OpenAI-compatible LLM API.
- API key only in `.env` or a Codespaces secret. Never write a key into any file in git.
- Package code lives in `qsqa/`; UI in `app.py`; evaluation in `eval/`; tests in `tests/`.

## Commands
- Install: `pip install -r requirements.txt`
- Run app: `streamlit run app.py`
- Tests: `pytest`
- Rebuild lexicon + source sentences (needs internet): `python scripts/build_data.py`
- Build dataset: `python eval/make_dataset.py --seed 42`
- Eval: `python eval/run_eval.py --split test --system baseline|llm|hybrid|all`

## Module owners
| Area | Files | Owner |
| --- | --- | --- |
| Detector + data | `qsqa/normalize.py`, `homoglyphs.py`, `lexicon.py`, `detector.py`, `injector.py`, `eval/make_dataset.py`, `scripts/` | Member A |
| LLM + eval | `qsqa/prompts.py`, `llm_corrector.py`, `pipeline.py`, `metrics.py`, `eval/run_eval.py` | Member B |
| UI + export + docs | `app.py`, `qsqa/export.py`, `README.md`, `.devcontainer/`, `.github/` | Member C |

## Rules for the agent
1. Work only inside the area of the member you are helping. Ask before editing another member's files.
2. Keep the shared `Issue` / `Token` interface in `qsqa/models.py` stable; a change needs a note in DECISIONS.md.
3. Every new function gets a pytest test. Run `pytest` before you finish.
4. Never edit `eval/data/test.jsonl` or tune anything on the test split. Tune on `dev` only.
5. LLM output must be parsed as JSON and validated; on failure fall back to the baseline.
6. Text is Unicode; always NFC-normalize. Never "fix" Kazakh letters into Russian ones.
7. No secrets, no large binaries, no generated files over 5 MB in git.
8. Write all code, comments, docs and commit messages in English.
9. Keep code simple; the member must be able to explain every line at the defense.
10. At the end of a session, write a short log in `agent-logs/` using `agent-logs/TEMPLATE.md`.
