"""Shared data structures. Every module talks through these two classes.

Changing the fields of `Issue` affects every team member's module, so any
change must be agreed and written down in DECISIONS.md first.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Token:
    """One word of the input text with its character offsets."""

    index: int  # position of the token in the token list
    start: int  # offset of the first character in the text
    end: int  # offset after the last character (text[start:end] == text)
    text: str


@dataclass
class Issue:
    """A likely OCR error and the suggested fix for it."""

    token_index: int
    start: int
    end: int
    original: str
    suggestion: str
    candidates: list[str] = field(default_factory=list)
    rule: str = ""  # which check found it, e.g. "mixed_script", "kazakh_letter", "llm"
    source: str = "baseline"  # "baseline" or "llm"
    confidence: float = 0.0
    reason: str = ""

    @property
    def id(self) -> str:
        """Stable id used by the UI to remember the user's decision."""
        return f"{self.token_index}:{self.start}:{self.end}"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["id"] = self.id
        return data
