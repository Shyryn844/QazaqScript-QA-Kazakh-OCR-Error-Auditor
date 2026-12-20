"""LLM corrector tests use a fake client, so they run offline and for free."""

import json
from types import SimpleNamespace

import pytest

from qsqa.llm_corrector import LLMConfig, LLMCorrector, LLMError, extract_json
from qsqa.models import Issue
from qsqa.normalize import tokenize
from qsqa.pipeline import analyze, merge


def _message(content=None, tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def _response(message):
    usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


def _tool_call(name, args, call_id="call_1"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=json.dumps(args, ensure_ascii=False)))


class FakeClient:
    """Plays back a list of prepared responses and records the requests."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def make_corrector(lexicon, responses):
    config = LLMConfig(api_key="test", model="fake-model")
    client = FakeClient(responses)
    return LLMCorrector(config=config, lexicon=lexicon, client=client, use_cache=False), client


def test_parses_json_answer(lexicon):
    answer = {"corrections": [{"index": 2, "suggestion": "қол", "reason": "context", "confidence": 0.9}]}
    corrector, _ = make_corrector(lexicon, [_response(_message(json.dumps(answer, ensure_ascii=False)))])
    tokens = tokenize("Біздің елде кол бар")
    issues = corrector.correct(tokens)
    assert len(issues) == 1
    assert (issues[0].original, issues[0].suggestion, issues[0].source) == ("кол", "қол", "llm")


def test_tool_loop_answers_lookup(lexicon):
    final = {"corrections": [{"index": 0, "suggestion": "қол", "reason": "lexicon", "confidence": 0.8}]}
    corrector, client = make_corrector(
        lexicon,
        [
            _response(_message(None, [_tool_call("lookup_word", {"word": "қол"})])),
            _response(_message(json.dumps(final, ensure_ascii=False))),
        ],
    )
    issues = corrector.correct(tokenize("кол"))
    assert issues[0].suggestion == "қол"
    tool_msg = client.requests[1]["messages"][-1]
    assert tool_msg["role"] == "tool"
    assert json.loads(tool_msg["content"]) == {"word": "қол", "in_lexicon": True, "frequency": 25}
    assert corrector.stats.tool_calls == 1


def test_invalid_suggestions_are_dropped(lexicon):
    answer = {
        "corrections": [
            {"index": 99, "suggestion": "x"},  # index out of range
            {"index": 0, "suggestion": "Біздің"},  # no change
            {"index": 1, "suggestion": "елде өте көп"},  # rewrite, not an OCR fix
        ]
    }
    corrector, _ = make_corrector(lexicon, [_response(_message("```json\n" + json.dumps(answer, ensure_ascii=False) + "\n```"))])
    assert corrector.correct(tokenize("Біздің елде")) == []


def test_bad_answer_raises(lexicon):
    corrector, _ = make_corrector(lexicon, [_response(_message("Sorry, I cannot help."))])
    with pytest.raises(LLMError):
        corrector.correct(tokenize("кол"))


def test_tools_rejected_falls_back_to_plain_call(lexicon):
    answer = {"corrections": []}
    corrector, client = make_corrector(lexicon, [RuntimeError("model does not support tools"), _response(_message(json.dumps(answer)))])
    assert corrector.correct(tokenize("кол")) == []
    assert "tools" not in client.requests[-1]


def test_pipeline_falls_back_to_baseline_when_llm_fails(lexicon):
    corrector, _ = make_corrector(lexicon, [RuntimeError("network down")])
    result = analyze("Бiздiң елде", mode="hybrid", lexicon=lexicon, corrector=corrector)
    assert result.mode == "baseline"
    assert result.warnings
    assert result.issues[0].suggestion == "Біздің"


def test_hybrid_merge_keeps_confident_baseline(lexicon):
    text = "Бiздiң елде кол"
    base = analyze(text, mode="baseline", lexicon=lexicon).issues
    answer = {"corrections": [{"index": 2, "suggestion": "қол", "confidence": 0.9}]}
    corrector, client = make_corrector(lexicon, [_response(_message(json.dumps(answer, ensure_ascii=False)))])
    result = analyze(text, mode="hybrid", lexicon=lexicon, corrector=corrector)
    assert [i.suggestion for i in result.issues] == ["Біздің", "қол"]
    assert "rule-based checker flagged" in client.requests[0]["messages"][1]["content"]
    assert merge(base, []) == base


def test_hybrid_merge_prefers_llm_when_both_find_same_error():
    baseline = Issue(
        token_index=0,
        start=0,
        end=4,
        original="кол",
        suggestion="қол",
        source="baseline",
        confidence=1.0,
    )
    llm = Issue(
        token_index=0,
        start=0,
        end=4,
        original="кол",
        suggestion="қол",
        source="llm",
        confidence=0.5,
    )

    assert merge([baseline], [llm]) == [llm]


def test_extract_json_handles_extra_text():
    assert extract_json('Here you go: {"corrections": []} done') == {"corrections": []}
    assert extract_json("") is None
