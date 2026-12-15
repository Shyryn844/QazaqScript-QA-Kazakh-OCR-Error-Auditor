"""Step 2 of the pipeline: the rule-based baseline detector (no LLM).

For every token we ask three questions:
1. Does it mix Latin and Cyrillic letters, or digits inside a Cyrillic word?
   -> almost certainly an OCR error; convert look-alikes to Cyrillic.
2. Is it a fully Latin word that becomes a known Kazakh word in Cyrillic?
   -> likely an OCR error ("Kepek" -> "Керек").
3. Is it unknown, while putting back a Kazakh letter (а->ә, к->қ, ...) gives a known word?
   -> likely a lost Kazakh letter.

The detector only suggests words that exist in the lexicon (except for case 1,
where fixing the script is safe even for an unknown word).
"""

from __future__ import annotations

import re
from itertools import combinations, product

from .homoglyphs import (
    KAZAKH_RESTORE,
    fully_convertible,
    is_cyrillic,
    script_profile,
    to_cyrillic,
)
from .lexicon import Lexicon, load_default_lexicon
from .models import Issue, Token
from .normalize import tokenize

MAX_CHANGED_LETTERS = 3  # at most this many Kazakh letters restored in one word
MAX_CANDIDATES = 5


def kazakh_variants(word: str, lexicon: Lexicon) -> list[str]:
    """Known words reachable by restoring up to 3 Kazakh letters, most frequent first."""
    positions = [i for i, ch in enumerate(word) if ch in KAZAKH_RESTORE]
    found: set[str] = set()
    for k in range(1, min(MAX_CHANGED_LETTERS, len(positions)) + 1):
        for chosen in combinations(positions, k):
            options = [KAZAKH_RESTORE[word[i]] for i in chosen]
            for replacement in product(*options):
                chars = list(word)
                for pos, new in zip(chosen, replacement):
                    chars[pos] = new
                candidate = "".join(chars)
                if candidate in lexicon:
                    found.add(candidate)
    return sorted(found, key=lambda w: (-lexicon.freq(w), w))[:MAX_CANDIDATES]


def check_token(token: Token, lexicon: Lexicon) -> Issue | None:
    """Return an Issue if this token looks like an OCR error, else None."""
    word = token.text
    profile = script_profile(word)
    letters = [c for c in word if c.isalpha()]
    if not letters:
        return None  # numbers like "2010" are not checked

    rule = ""
    base = word
    confidence = 0.0

    if profile["cyrillic"] and (profile["latin"] or profile["digit"]):
        # Mixed script inside one word. Keep the digits of numbers like "55-ші".
        is_number_with_suffix = re.match(r"^\d+-", word) is not None
        base = to_cyrillic(word, include_digits=not is_number_with_suffix)
        if base != word:
            rule = "digit_confusion" if not profile["latin"] else "mixed_script"
            confidence = 0.95
    elif profile["latin"] and not profile["cyrillic"]:
        # A pure Latin word: only flag it if it becomes a known Kazakh word.
        if fully_convertible(word) and len(word) > 1:
            converted = to_cyrillic(word)
            if converted in lexicon:
                base, rule, confidence = converted, "latin_word", 0.75
        if not rule:
            return None  # a real foreign word, acronym, URL, etc.

    if not any(is_cyrillic(c) for c in base):
        return None

    if base in lexicon:
        if not rule:
            return None  # known word, nothing to do
        candidates = [base]
    else:
        variants = kazakh_variants(base, lexicon)
        if variants:
            candidates = variants
            rule = f"{rule}+kazakh_letter" if rule else "kazakh_letter"
            confidence = max(confidence, 0.8 if len(variants) == 1 else 0.6)
        elif rule:
            candidates = [base]  # script fixed, word itself unknown
            confidence = min(confidence, 0.85)
        else:
            return None  # unknown word, no evidence of an OCR error

    return Issue(
        token_index=token.index,
        start=token.start,
        end=token.end,
        original=word,
        suggestion=candidates[0],
        candidates=candidates,
        rule=rule,
        source="baseline",
        confidence=round(confidence, 2),
        reason=_explain(rule),
    )


def _explain(rule: str) -> str:
    parts = {
        "mixed_script": "Latin and Cyrillic letters mixed in one word",
        "digit_confusion": "a digit used in place of a letter",
        "latin_word": "Latin letters that spell a Kazakh word in Cyrillic",
        "kazakh_letter": "a Kazakh letter seems to be lost (e.g. қ read as к)",
    }
    return "; ".join(parts[p] for p in rule.split("+") if p in parts)


def detect(text: str, lexicon: Lexicon | None = None) -> list[Issue]:
    """Run the baseline detector over a whole text."""
    lexicon = lexicon or load_default_lexicon()
    issues = []
    for token in tokenize(text):
        issue = check_token(token, lexicon)
        if issue is not None:
            issues.append(issue)
    return issues
