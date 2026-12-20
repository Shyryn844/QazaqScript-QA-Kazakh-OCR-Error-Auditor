"""Kazakh word list with frequencies, used to check if a word exists."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

DEFAULT_LEXICON_PATH = Path(__file__).resolve().parent.parent / "data" / "lexicon" / "kk_words.tsv"


class Lexicon:
    """A set of known lowercase Kazakh word forms and how often each was seen."""

    def __init__(self, freqs: dict[str, int] | None = None):
        self._freqs: dict[str, int] = {w.lower(): f for w, f in (freqs or {}).items()}

    @classmethod
    def from_tsv(cls, path: str | Path) -> "Lexicon":
        freqs: dict[str, int] = {}
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                word, _, freq = line.partition("\t")
                freqs[word.lower()] = freqs.get(word.lower(), 0) + int(freq or 1)
        return cls(freqs)

    def __contains__(self, word: str) -> bool:
        return word.lower() in self._freqs

    def __len__(self) -> int:
        return len(self._freqs)

    def freq(self, word: str) -> int:
        return self._freqs.get(word.lower(), 0)


@lru_cache(maxsize=1)
def load_default_lexicon() -> Lexicon:
    """Load the bundled lexicon once and reuse it."""
    return Lexicon.from_tsv(DEFAULT_LEXICON_PATH)
