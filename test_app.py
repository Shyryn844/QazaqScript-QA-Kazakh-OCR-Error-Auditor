"""Smoke test of the Streamlit UI in baseline mode (no API key needed)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_analyzes_and_exports(monkeypatch):
    for var in ("QSQA_LLM_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr("qsqa.llm_corrector._load_dotenv", lambda: None)
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.text_area(key="input_text").set_value("Бiздiң елде 6ала барды").run()
    at.button[1].click().run()  # "Analyze" (index 0 is "Load sample")
    assert not at.exception
    assert any("likely errors" in s.value for s in at.subheader)
    accept_all = next(b for b in at.button if b.label == "Accept all")
    accept_all.click().run()
    corrected = [t for t in at.text_area if t.label == "Corrected text"][0]
    assert corrected.value == "Біздің елде бала барды"
