# QazaqScript QA — Kazakh OCR Error Auditor

Many OCR tools misread Kazakh-specific letters (ә ғ қ ң ө ұ ү һ і) and confuse Latin and
Cyrillic letters that look the same. **QazaqScript QA** helps students and anyone digitizing
Kazakh texts: it finds likely OCR errors, suggests context-aware corrections, lets the user
accept, reject or edit each one, and exports the clean text with a change report.

| Error type | Example (OCR output → correct) | Found by |
| --- | --- | --- |
| Latin/Cyrillic homoglyph | `Бiздiң` (Latin i) → `Біздің` | rules + LLM |
| Lost Kazakh letter | `Казакстан` → `Қазақстан` | rules (lexicon) + LLM |
| Digit instead of letter | `6ала` → `бала` | rules + LLM |
| Real-word error | `кол` → `қол` (both are words; only context tells) | LLM only |

## How it works

```
raw OCR text
   │  1. normalize   (qsqa/normalize.py)   Unicode NFC, odd spaces, tokens with offsets
   ▼
   │  2. detect      (qsqa/detector.py)    rule-based baseline: mixed scripts, digits,
   │                                       Kazakh-letter restoration checked against a lexicon
   ▼
   │  3. correct     (qsqa/llm_corrector.py) LLM sees numbered tokens + baseline hints,
   │                                       can call tools lookup_word / kazakh_variants,
   │                                       answers in validated JSON
   ▼
   │  4. review      (app.py)              Streamlit: highlights, Accept / Reject / Edit
   ▼
   │  5. export      (qsqa/export.py)      corrected .txt + .json report + .csv change log
```

Three modes: **baseline** (rules only, works offline with no API key), **llm** (LLM only) and
**hybrid** (rules + LLM, recommended). If the LLM fails, the app falls back to baseline and says so.

## Quick start (local machine)

Requirements: Python 3.11+ and git.

```bash
git clone https://github.com/<your-team>/qazaqscript-qa.git
cd qazaqscript-qa
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # optional: add an LLM API key (see below)
streamlit run app.py
```

Open http://localhost:8501, press **Load sample**, then **Analyze**.

## Run in GitHub Codespaces

1. Push this repo to GitHub.
2. On the repo page: **Code → Codespaces → Create codespace on main**.
3. Wait for the container to build (it installs `requirements.txt` automatically, ~2 min).
4. In the terminal: `streamlit run app.py`. Codespaces opens port 8501 in the browser
   (or open the **Ports** tab and click the globe icon next to 8501).
5. Optional LLM key: either edit `.env` in the codespace, or (better) add a Codespaces secret
   named `QSQA_LLM_API_KEY` in **GitHub → Settings → Codespaces → Secrets** and give this repo
   access, then rebuild/restart the codespace.

## LLM setup

Any OpenAI-compatible API works. Settings go in `.env` (never committed):

| Variable | Default | Meaning |
| --- | --- | --- |
| `QSQA_LLM_API_KEY` | (empty) | API key. Without it, only baseline mode is available. |
| `QSQA_LLM_BASE_URL` | `https://openrouter.ai/api/v1` | API endpoint. |
| `QSQA_LLM_MODEL` | `openrouter/free` | Model id. For stable eval numbers, set one fixed model. |
| `QSQA_LLM_USE_TOOLS` | `1` | Set `0` if the model does not support tool calling. |

OpenRouter has free models (key at https://openrouter.ai/keys). OpenAI or a local Ollama server
also work; see `.env.example`. LLM answers are cached in `.cache/llm/`, so a repeated demo
does not depend on the network.

## Evaluation

We test on **200 clean Kazakh sentences** from the UD Kazakh treebank, held out from the lexicon,
with **synthetic OCR errors** injected reproducibly (`seed=42`): homoglyph swaps, lost Kazakh
letters (one letter, or every Kazakh letter in the word), and digit confusions. About 20% of
sentences stay clean, to measure over-correction. Split: `dev` 50 sentences (tuning),
`test` 150 sentences (final numbers only).

```bash
python eval/make_dataset.py --seed 42                 # rebuild dev/test from source sentences
python eval/run_eval.py --split test --system baseline
python eval/run_eval.py --split test --system all     # baseline + llm + hybrid (needs a key)
```

Metrics are word-level: detection precision / recall / F1, correction accuracy (fix equals
the gold word), errors fixed end-to-end, sentence exact match, and over-correction rate on
clean sentences. Results are saved to `eval/results/`.

### Results (test split, 150 sentences, 225 injected errors)

| System | Precision | Recall | F1 | Correction acc. | Errors fixed | Exact match | Over-correction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 1.000 | 0.938 | 0.968 | 0.986 | 0.924 | 0.893 | 0.000 |
| llm | not run on all 150 (free API limit), see the 5-sentence table below | | | | | | |
| hybrid | not run on all 150 (free API limit), see the 5-sentence table below | | | | | | |

### Quick run (test split, first 5 sentences only, `--limit 5`)

Model: `openrouter/free` (OpenRouter picks a free model itself, so the exact model can change between runs). `QSQA_LLM_USE_TOOLS=0`.

| System | Precision | Recall | F1 | Correction acc. | Errors fixed | Exact match | Over-correction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| llm | 1.000 | 0.571 | 0.727 | 1.000 | 0.571 | 0.800 | 0.000 |
| hybrid | 1.000 | 0.714 | 0.833 | 1.000 | 0.714 | 0.800 | 0.000 |

5 sentences are too few to draw strong conclusions. On these 5 the rules already find every error, so the LLM adds nothing here and misses some errors. Hybrid is better than LLM alone.

Baseline recall by error type: homoglyph 1.00, digit 1.00, **Kazakh letter 0.83**. The rules
miss Kazakh-letter errors when the correct word is not in our 7.3k-word lexicon, or when the
damaged word is itself a real word (`кол`/`қол`). That is the gap the LLM is meant to close.
_TODO (team): fill the llm and hybrid rows with your own runs, name the exact model, and
discuss the results and failure cases in REFLECTION.md._

## Tests

```bash
pytest
```

Tests cover normalization, the detector, the injector and metrics, export, the LLM corrector
(with a fake client, so no key or network is needed) and a smoke test of the Streamlit UI.
GitHub Actions runs them on every push (`.github/workflows/tests.yml`).

## Repository layout

```
app.py                  Streamlit review UI
qsqa/                   the package
  models.py             Token and Issue data classes (shared interface)
  normalize.py          NFC + tokenization
  homoglyphs.py         character tables
  lexicon.py            Kazakh word list
  detector.py           rule-based baseline
  prompts.py            LLM prompt + tool schemas
  llm_corrector.py      LLM client, tool loop, JSON validation, cache
  pipeline.py           runs baseline / llm / hybrid
  export.py             apply decisions, .txt / .json / .csv
  injector.py           synthetic OCR errors (eval)
  metrics.py            word-level metrics (eval)
data/lexicon/           kk_words.tsv (word, frequency)
data/samples/           sample OCR text for the demo
eval/                   make_dataset.py, run_eval.py, data/, results/
scripts/build_data.py   downloads open sources and rebuilds lexicon + source sentences
tests/                  pytest suite
agent-logs/             records of AI coding-agent sessions
PLAN.md  AGENTS.md  DECISIONS.md  REFLECTION.md
```

## Team

| Member | Part | Main files |
| --- | --- | --- |
| _Name A_ | Detector + data | `qsqa/normalize.py`, `homoglyphs.py`, `lexicon.py`, `detector.py`, `injector.py`, `eval/make_dataset.py`, `scripts/build_data.py` |
| _Name B_ | LLM + evaluation | `qsqa/prompts.py`, `llm_corrector.py`, `pipeline.py`, `metrics.py`, `eval/run_eval.py` |
| _Name C_ | UI + export + docs | `app.py`, `qsqa/export.py`, README, `.devcontainer/`, CI |

## Data sources and licences

- Eval sentences and part of the lexicon: [UD_Kazakh-KTB](https://github.com/UniversalDependencies/UD_Kazakh-KTB), CC BY-SA 4.0.
- Word frequencies: [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords) (Kazakh, OpenSubtitles 2018), MIT.

Details in `eval/data/SOURCES.md`.

## Limitations

- The errors in the eval set are synthetic; real OCR output also has merged/split words and
  broken punctuation, which this tool does not fix.
- The lexicon is small (7.3k word forms), so rare correct words cannot be confirmed.
- Free LLM models change over time; fix the model id before reporting numbers.

## Demo video

A 3–5 minute demo (sample text → Analyze → Accept / Reject / Edit → Export → evaluation table):
https://drive.google.com/drive/folders/1MoMu5MRV8L41UgJDv0mFE5Hu-cYwLcli
