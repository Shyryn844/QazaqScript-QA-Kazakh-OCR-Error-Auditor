import random

from qsqa.injector import damage_word, inject, make_example
from qsqa.metrics import Counts, score_sentence, summarize
from qsqa.models import Issue
from qsqa.normalize import tokenize

SENTENCE = "Қазақстан осы өңірдегі бейбітшілікті қолдайды."


def test_injection_is_reproducible():
    a = make_example("x", SENTENCE, random.Random(1))
    b = make_example("x", SENTENCE, random.Random(1))
    assert a == b


def test_injected_errors_keep_tokens_aligned():
    rng = random.Random(0)
    for _ in range(200):
        noisy, errors = inject(SENTENCE, rng)
        noisy_tokens, clean_tokens = tokenize(noisy), tokenize(SENTENCE)
        assert len(noisy_tokens) == len(clean_tokens)
        for e in errors:
            assert noisy[e.start : e.end] == e.wrong
            assert clean_tokens[e.token_index].text == e.right
            assert e.wrong != e.right


def test_damage_word_types():
    rng = random.Random(0)
    assert damage_word("сөз", "homoglyph", rng) in {"cөз"}
    assert damage_word("бала", "digit", rng) == "6ала"
    assert damage_word("ерте", "kazakh_letter", rng) is None


def _issue(idx, text, suggestion):
    tok = tokenize(text)[idx]
    return Issue(idx, tok.start, tok.end, tok.text, suggestion)


def test_metrics_count_tp_fp_fn_and_fixes():
    example = {
        "id": "t",
        "clean": "Біздің елде қол бар",
        "noisy": "Бiздiң елде кол бар",
        "errors": [
            {"token_index": 0, "type": "homoglyph"},
            {"token_index": 2, "type": "kazakh_letter"},
        ],
    }
    counts = Counts()
    issues = [_issue(0, example["noisy"], "Біздің"), _issue(3, example["noisy"], "бәр")]
    score_sentence(counts, example, issues)
    m = summarize(counts)
    assert (m["tp"], m["fp"], m["fn"]) == (1, 1, 1)
    assert m["detection_precision"] == 0.5
    assert m["detection_recall"] == 0.5
    assert m["correction_accuracy"] == 1.0
    assert m["recall_by_type"] == {"homoglyph": 1.0, "kazakh_letter": 0.0}


def test_over_correction_on_clean_sentence():
    example = {"id": "c", "clean": "елде бар", "noisy": "елде бар", "errors": []}
    counts = Counts()
    score_sentence(counts, example, [_issue(1, "елде бар", "бәр")])
    assert summarize(counts)["over_correction_rate"] == 1.0
