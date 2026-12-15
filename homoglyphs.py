"""Character tables for Kazakh OCR errors.

Three kinds of confusion are covered:
1. Latin letters that look like Cyrillic ones (homoglyphs): "a" vs "а".
2. Kazakh-specific letters that OCR flattens to their Russian look-alike: "қ" -> "к".
3. Digits that look like letters: "0" vs "О".

The detector uses the tables in the "repair" direction; the dataset injector
uses them in the "damage" direction.
"""

from __future__ import annotations

# --- Repair direction -------------------------------------------------------

# Latin character -> Cyrillic character it is usually mistaken for.
LATIN_TO_CYRILLIC: dict[str, str] = {
    "a": "а", "A": "А",
    "e": "е", "E": "Е",
    "o": "о", "O": "О",
    "p": "р", "P": "Р",
    "c": "с", "C": "С",
    "x": "х", "X": "Х",
    "y": "у", "Y": "У",
    "k": "к", "K": "К",
    "H": "Н", "B": "В", "M": "М", "T": "Т",
    "i": "і", "I": "І",  # Kazakh "і" looks exactly like Latin "i"
    "h": "һ",  # Kazakh "һ" looks like Latin "h"
}

# Digit -> Cyrillic letter it is usually mistaken for.
DIGIT_TO_CYRILLIC: dict[str, str] = {"0": "О", "3": "З", "6": "б"}

# Russian/base letter -> Kazakh letters OCR may have flattened into it.
KAZAKH_RESTORE: dict[str, list[str]] = {
    "а": ["ә"], "А": ["Ә"],
    "г": ["ғ"], "Г": ["Ғ"],
    "к": ["қ"], "К": ["Қ"],
    "н": ["ң"], "Н": ["Ң"],
    "о": ["ө"], "О": ["Ө"],
    "у": ["ұ", "ү"], "У": ["Ұ", "Ү"],
}

KAZAKH_SPECIFIC = set("әғқңөұүһіӘҒҚҢӨҰҮҺІ")

# --- Damage direction (used by eval/make_dataset.py) -----------------------

# Cyrillic letter -> Latin look-alike (homoglyph error).
CYRILLIC_TO_LATIN: dict[str, str] = {
    "а": "a", "А": "A",
    "е": "e", "Е": "E",
    "о": "o", "О": "O",
    "р": "p", "Р": "P",
    "с": "c", "С": "C",
    "х": "x", "Х": "X",
    "у": "y", "У": "Y",
    "Н": "H", "В": "B", "М": "M", "Т": "T", "К": "K",
}

# Kazakh letter -> what OCR without Kazakh support tends to output.
KAZAKH_LOSS: dict[str, str] = {
    "ә": "а", "Ә": "А",
    "ғ": "г", "Ғ": "Г",
    "қ": "к", "Қ": "К",
    "ң": "н", "Ң": "Н",
    "ө": "о", "Ө": "О",
    "ұ": "у", "Ұ": "У",
    "ү": "у", "Ү": "У",
    "һ": "h", "Һ": "H",
    "і": "i", "І": "I",  # Cyrillic і -> Latin i
}

# Cyrillic letter -> digit look-alike.
CYRILLIC_TO_DIGIT: dict[str, str] = {"О": "0", "о": "0", "З": "3", "б": "6"}


def is_cyrillic(ch: str) -> bool:
    return "Ѐ" <= ch <= "ӿ"


def is_latin(ch: str) -> bool:
    return ch.isascii() and ch.isalpha()


def script_profile(word: str) -> dict[str, bool]:
    """Which scripts appear in a word."""
    return {
        "cyrillic": any(is_cyrillic(c) for c in word),
        "latin": any(is_latin(c) for c in word),
        "digit": any(c.isdigit() for c in word),
    }


def to_cyrillic(word: str, include_digits: bool = True) -> str:
    """Replace Latin homoglyphs (and optionally digits) with Cyrillic letters."""
    out = []
    all_upper = word.isupper()
    for i, ch in enumerate(word):
        if ch in LATIN_TO_CYRILLIC:
            out.append(LATIN_TO_CYRILLIC[ch])
        elif include_digits and ch in DIGIT_TO_CYRILLIC:
            letter = DIGIT_TO_CYRILLIC[ch]
            # Inside a lowercase word "0" is "о", not "О". At the start of a word we
            # cannot know, so we keep the table's default.
            if i > 0 and not all_upper:
                letter = letter.lower()
            out.append(letter)
        else:
            out.append(ch)
    return "".join(out)


def fully_convertible(word: str) -> bool:
    """True if every Latin letter in the word has a Cyrillic look-alike."""
    return all(ch in LATIN_TO_CYRILLIC for ch in word if is_latin(ch))
