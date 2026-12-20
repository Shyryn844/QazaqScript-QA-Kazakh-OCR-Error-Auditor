"""Word-level evaluation metrics.

All injected errors keep the number of characters, so the noisy sentence and
the clean sentence have the same tokens at the same offsets. That lets us
compare word by word:
- a gold error  = a token where noisy != clean
- a prediction  = a token the system flagged, with its suggested word
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from .models import Issue
from .normalize import tokenize


@dataclass
class Counts:
    tp: int = 0  # flagged and really wrong
    fp: int = 0  # flagged but actually correct
    fn: int = 0  # wrong but not flagged
    correct_fix: int = 0  # flagged, really wrong, and suggestion == gold word
    sentences: int = 0
    exact_match: int = 0  # corrected sentence == clean sentence (accepting every suggestion)
    clean_sentences: int = 0
    clean_changed: int = 0  # clean sentences where the system changed something
    by_type_total: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    by_type_found: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    by_type_fixed: dict[str, int] = field(default_factory=lambda: defaultdict(int))


def score_sentence(counts: Counts, example: dict, issues: list[Issue]) -> None:
    """Add one sentence's results to the running counts."""
    noisy_tokens = tokenize(example["noisy"])
    clean_tokens = tokenize(example["clean"])
    assert len(noisy_tokens) == len(clean_tokens), f"token mismatch in {example['id']}"

    gold = {i: c.text for i, (n, c) in enumerate(zip(noisy_tokens, clean_tokens)) if n.text != c.text}
    gold_type = {e["token_index"]: e["type"] for e in example["errors"]}
    predicted = {issue.token_index: issue.suggestion for issue in issues}

    for idx, right in gold.items():
        etype = gold_type.get(idx, "unknown")
        counts.by_type_total[etype] += 1
        if idx in predicted:
            counts.tp += 1
            counts.by_type_found[etype] += 1
            if predicted[idx] == right:
                counts.correct_fix += 1
                counts.by_type_fixed[etype] += 1
        else:
            counts.fn += 1
    counts.fp += sum(1 for idx in predicted if idx not in gold)

    corrected = [predicted.get(i, t.text) for i, t in enumerate(noisy_tokens)]
    counts.sentences += 1
    if corrected == [t.text for t in clean_tokens]:
        counts.exact_match += 1
    if not gold:
        counts.clean_sentences += 1
        if predicted:
            counts.clean_changed += 1


def _div(a: float, b: float) -> float:
    return round(a / b, 4) if b else 0.0


def summarize(counts: Counts) -> dict:
    precision = _div(counts.tp, counts.tp + counts.fp)
    recall = _div(counts.tp, counts.tp + counts.fn)
    f1 = _div(2 * precision * recall, precision + recall)
    return {
        "detection_precision": precision,
        "detection_recall": recall,
        "detection_f1": f1,
        "correction_accuracy": _div(counts.correct_fix, counts.tp),
        "end_to_end_fix_rate": _div(counts.correct_fix, counts.tp + counts.fn),
        "sentence_exact_match": _div(counts.exact_match, counts.sentences),
        "over_correction_rate": _div(counts.clean_changed, counts.clean_sentences),
        "tp": counts.tp,
        "fp": counts.fp,
        "fn": counts.fn,
        "sentences": counts.sentences,
        "recall_by_type": {t: _div(counts.by_type_found[t], n) for t, n in sorted(counts.by_type_total.items())},
        "fix_rate_by_type": {t: _div(counts.by_type_fixed[t], n) for t, n in sorted(counts.by_type_total.items())},
    }
