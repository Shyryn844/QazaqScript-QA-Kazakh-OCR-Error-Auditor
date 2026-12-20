"""Synthetic OCR error injector used to build the eval dataset.

It damages clean Kazakh sentences the way OCR does, and records exactly what it
changed, so we know the right answer for every error.
"""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from .homoglyphs import CYRILLIC_TO_DIGIT, CYRILLIC_TO_LATIN, KAZAKH_LOSS
from .normalize import tokenize

ERROR_TABLES = {
    "kazakh_letter": KAZAKH_LOSS,
    "homoglyph": CYRILLIC_TO_LATIN,
    "digit": CYRILLIC_TO_DIGIT,
}
# How often each error type is chosen (when the word allows it).
TYPE_WEIGHTS = {"kazakh_letter": 0.5, "homoglyph": 0.4, "digit": 0.1}
# How many damaged words per sentence: 0 (about 20% stay clean), 1, 2 or 3.
COUNT_WEIGHTS = {0: 0.2, 1: 0.4, 2: 0.25, 3: 0.15}
# Chance that a Kazakh-letter error flattens all Kazakh letters of the word, not just one.
FLATTEN_ALL_PROB = 0.5


@dataclass
class InjectedError:
    token_index: int
    start: int
    end: int
    wrong: str  # the damaged word
    right: str  # the clean word (gold answer)
    type: str


def damage_word(word: str, error_type: str, rng: random.Random) -> str | None:
    """Change one character of the word using the given error table, or None if impossible."""
    table = ERROR_TABLES[error_type]
    positions = [i for i, ch in enumerate(word) if ch in table]
    if error_type == "digit":
        # Digits only make sense at the start of a word or between letters.
        positions = [i for i in positions if word[i] in "ОЗ" or i == 0 or word[i - 1].isalpha()]
    if not positions:
        return None
    if error_type == "kazakh_letter" and len(positions) > 1 and rng.random() < FLATTEN_ALL_PROB:
        # OCR without Kazakh support usually flattens EVERY Kazakh letter in the word.
        return "".join(table.get(ch, ch) for ch in word)
    pos = rng.choice(positions)
    return word[:pos] + table[word[pos]] + word[pos + 1 :]


def inject(sentence: str, rng: random.Random) -> tuple[str, list[InjectedError]]:
    """Return the damaged sentence and the list of injected errors."""
    tokens = [t for t in tokenize(sentence) if any(c.isalpha() for c in t.text)]
    n_errors = rng.choices(list(COUNT_WEIGHTS), weights=list(COUNT_WEIGHTS.values()))[0]
    n_errors = min(n_errors, len(tokens))
    chosen = rng.sample(tokens, n_errors)

    errors: list[InjectedError] = []
    noisy = sentence
    # Damage from the end of the sentence so earlier offsets stay valid
    # (all our errors keep the word length, but this keeps the code safe anyway).
    for tok in sorted(chosen, key=lambda t: t.start, reverse=True):
        types = list(TYPE_WEIGHTS)
        weights = list(TYPE_WEIGHTS.values())
        damaged = None
        while types and damaged is None:
            error_type = rng.choices(types, weights=weights)[0]
            damaged = damage_word(tok.text, error_type, rng)
            if damaged is None:
                i = types.index(error_type)
                types.pop(i)
                weights.pop(i)
        if damaged is None:
            continue
        noisy = noisy[: tok.start] + damaged + noisy[tok.end :]
        errors.append(InjectedError(tok.index, tok.start, tok.start + len(damaged), damaged, tok.text, error_type))
    errors.sort(key=lambda e: e.start)
    return noisy, errors


def make_example(sentence_id: str, sentence: str, rng: random.Random) -> dict:
    noisy, errors = inject(sentence, rng)
    return {"id": sentence_id, "clean": sentence, "noisy": noisy, "errors": [asdict(e) for e in errors]}
