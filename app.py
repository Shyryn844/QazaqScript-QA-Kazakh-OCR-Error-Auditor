"""Step 4 of the pipeline: the Streamlit review UI.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

from qsqa.export import ACCEPT, EDIT, PENDING, REJECT, Decision, apply_decisions, summarize, to_csv, to_json
from qsqa.lexicon import load_default_lexicon
from qsqa.llm_corrector import LLMConfig, LLMCorrector
from qsqa.pipeline import analyze

SAMPLE_PATH = Path(__file__).parent / "data" / "samples" / "sample_ocr.txt"
MODE_LABELS = {
    "baseline": "Baseline (rules only, no API key needed)",
    "hybrid": "Baseline + LLM (recommended)",
    "llm": "LLM only",
}
ACTION_LABELS = {PENDING: "Pending", ACCEPT: "Accept", REJECT: "Reject", EDIT: "Edit"}
COLORS = {"baseline": "#ffe08a", "llm": "#b5e3ff"}

st.set_page_config(page_title="QazaqScript QA", page_icon="📝", layout="wide")


@st.cache_resource
def get_lexicon():
    return load_default_lexicon()


def highlight(text: str, issues) -> str:
    """Return HTML of the text with each issue wrapped in a coloured <mark>."""
    parts, pos = [], 0
    for n, issue in enumerate(sorted(issues, key=lambda i: i.start), start=1):
        parts.append(html.escape(text[pos : issue.start]))
        color = COLORS.get(issue.source, "#ffe08a")
        title = html.escape(f"#{n}: {issue.original} → {issue.suggestion} ({issue.reason})")
        parts.append(
            f'<mark style="background:{color};padding:0 2px;border-radius:3px" title="{title}">'
            f"{html.escape(text[issue.start:issue.end])}<sup>{n}</sup></mark>"
        )
        pos = issue.end
    parts.append(html.escape(text[pos:]))
    return "<div style='line-height:1.9;white-space:pre-wrap'>" + "".join(parts) + "</div>"


def main() -> None:
    st.title("QazaqScript QA")
    st.caption("Kazakh OCR error auditor: find likely OCR errors, review the suggestions, export clean text.")

    config = LLMConfig.from_env()
    with st.sidebar:
        st.header("Settings")
        modes = list(MODE_LABELS)
        default_mode = "hybrid" if config.available else "baseline"
        mode = st.radio("Mode", modes, index=modes.index(default_mode), format_func=MODE_LABELS.get)
        if config.available:
            st.success(f"LLM: `{config.model}`")
        else:
            st.warning("No LLM API key found. Baseline mode works; add a key in `.env` to use the LLM.")
        min_conf = st.slider("Hide suggestions below confidence", 0.0, 1.0, 0.0, 0.05)
        st.markdown(
            "<span style='background:#ffe08a;padding:0 4px'>rules</span> "
            "<span style='background:#b5e3ff;padding:0 4px'>LLM</span>",
            unsafe_allow_html=True,
        )

    col_in, col_btn = st.columns([4, 1])
    with col_in:
        uploaded = st.file_uploader("Upload OCR text (.txt)", type=["txt"])
    with col_btn:
        st.write("")
        if st.button("Load sample") and SAMPLE_PATH.exists():
            st.session_state["input_text"] = SAMPLE_PATH.read_text(encoding="utf-8")
    if uploaded is not None and st.session_state.get("uploaded_id") != uploaded.file_id:
        # Load each uploaded file once, so later edits in the text area are kept.
        st.session_state["uploaded_id"] = uploaded.file_id
        st.session_state["input_text"] = uploaded.read().decode("utf-8", errors="replace")
    text = st.text_area("…or paste the text here", key="input_text", height=180)

    if st.button("Analyze", type="primary", disabled=not text.strip()):
        corrector = LLMCorrector(config=config, lexicon=get_lexicon()) if mode != "baseline" else None
        with st.spinner("Checking the text…"):
            result = analyze(text, mode=mode, lexicon=get_lexicon(), corrector=corrector)
        st.session_state["result"] = result
        st.session_state["decisions"] = {}
        for key in [k for k in st.session_state if k.startswith(("act_", "edit_"))]:
            del st.session_state[key]  # forget the widgets of the previous analysis

    result = st.session_state.get("result")
    if result is None:
        st.info("Paste or upload OCR text, then press Analyze.")
        return

    for warning in result.warnings:
        st.warning(warning)

    decisions: dict[str, Decision] = st.session_state["decisions"]
    issues = [i for i in result.issues if i.confidence >= min_conf]

    st.subheader(f"Found {len(issues)} likely errors (mode: {result.mode})")
    st.markdown(highlight(result.text, issues), unsafe_allow_html=True)

    def set_all(action: str, min_confidence: float = 0.0) -> None:
        # Update both our decisions and the radio widgets' own state, otherwise
        # the radios (still showing the old choice) would overwrite the change.
        for i in issues:
            if i.confidence >= min_confidence:
                decisions[i.id] = Decision(action)
                st.session_state[f"act_{i.id}"] = action

    if issues:
        b1, b2, b3 = st.columns(3)
        if b1.button("Accept all"):
            set_all(ACCEPT)
        if b2.button("Accept all with confidence ≥ 0.9"):
            set_all(ACCEPT, 0.9)
        if b3.button("Reset decisions"):
            set_all(PENDING)

    st.subheader("Review")
    for n, issue in enumerate(sorted(issues, key=lambda i: i.start), start=1):
        current = decisions.get(issue.id, Decision())
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 2, 3])
            c1.markdown(
                f"**#{n}** `{issue.original}` → **`{issue.suggestion}`**  \n"
                f"<small>{html.escape(issue.reason)} · {issue.source} · confidence {issue.confidence:.2f}</small>",
                unsafe_allow_html=True,
            )
            actions = list(ACTION_LABELS)
            if f"act_{issue.id}" not in st.session_state:
                st.session_state[f"act_{issue.id}"] = current.action
            action = c2.radio(
                "Decision", actions, key=f"act_{issue.id}",
                format_func=ACTION_LABELS.get, horizontal=True, label_visibility="collapsed",
            )
            value = current.value
            if action == EDIT:
                options = list(dict.fromkeys(issue.candidates + [issue.original]))
                value = c3.text_input("Your correction", value=value or options[0], key=f"edit_{issue.id}")
                if len(options) > 1:
                    c3.caption("Other candidates: " + ", ".join(options))
            decisions[issue.id] = Decision(action, value)

    corrected = apply_decisions(result.text, result.issues, decisions)
    counts = summarize(result.issues, decisions)
    st.subheader("Export")
    st.caption(
        f"Accepted {counts['accept']}, edited {counts['edit']}, rejected {counts['reject']}, "
        f"pending {counts['pending']} (pending suggestions are not applied)."
    )
    st.text_area("Corrected text", corrected, height=180)
    d1, d2, d3 = st.columns(3)
    d1.download_button("Download .txt", corrected, "corrected.txt", "text/plain")
    d2.download_button(
        "Download report .json", to_json(result.text, corrected, result.issues, decisions, result.mode),
        "qazaqscript_report.json", "application/json",
    )
    d3.download_button("Download changes .csv", to_csv(result.issues, decisions), "qazaqscript_changes.csv", "text/csv")


if __name__ == "__main__":
    main()
