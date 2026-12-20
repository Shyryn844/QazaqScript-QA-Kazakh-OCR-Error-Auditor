"""Shared test fixtures."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from qsqa.lexicon import Lexicon  # noqa: E402


@pytest.fixture
def lexicon() -> Lexicon:
    """A tiny lexicon so tests do not depend on the big word list."""
    return Lexicon(
        {
            "қазақстан": 50, "осы": 80, "өңірдегі": 5, "бейбітшілікті": 3, "қолдайды": 7,
            "біздің": 40, "елде": 20, "сізге": 10, "ерекше": 15, "керек": 60, "бала": 30,
            "мектепке": 8, "барды": 12, "қол": 25, "кол": 1, "өз": 30, "үлкен": 20, "ұлкен": 1,
        }
    )
