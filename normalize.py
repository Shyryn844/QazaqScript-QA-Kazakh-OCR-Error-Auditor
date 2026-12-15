"""Step 1 of the pipeline: clean the raw OCR text and split it into tokens."""

from __future__ import annotations

import re
import unicodedata

from .models import Token

# A token is a run of letters/digits, optionally joined by a hyphen or apostrophe
# ("55-ші", "Еуропа-Азия"). Punctuation and spaces are not tokens.
TOKEN_RE = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")

# Invisible or exotic space characters that OCR tools often produce.
_SPACE_LIKE = {
    " ": " ",  # no-break space
    " ": " ",  # figure space
    " ": " ",  # narrow no-break space
    "​": "",  # zero-width space
    "﻿": "",  # byte order mark
}


def normalize(text: str) -> str:
    """Return the text in Unicode NFC form with odd spaces cleaned up.

    NFC matters for Kazakh: a letter like "ә" can be stored as one code point
    or as "а" + combining mark. After NFC both look the same to our code.
    """
    text = unicodedata.normalize("NFC", text)
    for bad, good in _SPACE_LIKE.items():
        text = text.replace(bad, good)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse runs of spaces/tabs, but keep line breaks.
    text = re.sub(r"[ \t]+", " ", text)
    return text


def tokenize(text: str) -> list[Token]:
    """Split text into word tokens, keeping their character offsets."""
    return [
        Token(index=i, start=m.start(), end=m.end(), text=m.group())
        for i, m in enumerate(TOKEN_RE.finditer(text))
    ]
