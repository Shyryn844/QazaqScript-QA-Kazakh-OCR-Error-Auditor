import csv
import io
import json

import pytest

from qsqa.export import ACCEPT, EDIT, REJECT, Decision, apply_decisions, summarize, to_csv, to_json
from qsqa.models import Issue

TEXT = "Бiздiң елде кол бар"


def make_issues():
    return [
        Issue(0, 0, 6, "Бiздiң", "Біздің", source="baseline", confidence=0.95),
        Issue(2, 12, 15, "кол", "қол", source="llm", confidence=0.8),
    ]


def test_only_accepted_or_edited_changes_apply():
    issues = make_issues()
    assert apply_decisions(TEXT, issues, {}) == TEXT  # pending = no change
    decisions = {issues[0].id: Decision(ACCEPT), issues[1].id: Decision(REJECT)}
    assert apply_decisions(TEXT, issues, decisions) == "Біздің елде кол бар"


def test_edit_can_change_length():
    issues = make_issues()
    decisions = {issues[0].id: Decision(ACCEPT), issues[1].id: Decision(EDIT, "қолы")}
    assert apply_decisions(TEXT, issues, decisions) == "Біздің елде қолы бар"


def test_mismatch_is_detected():
    with pytest.raises(ValueError):
        apply_decisions("something else entirely", make_issues(), {make_issues()[0].id: Decision(ACCEPT)})


def test_summarize_counts_each_decision_and_total():
    issues = [
        Issue(i, i, i + 1, "x", "y")
        for i in range(4)
    ]
    decisions = {
        issues[0].id: Decision(ACCEPT),
        issues[1].id: Decision(REJECT),
        issues[2].id: Decision(EDIT, "z"),
    }

    assert summarize(issues, decisions) == {
        "accept": 1,
        "reject": 1,
        "edit": 1,
        "pending": 1,
        "total": 4,
    }


def test_empty_edit_keeps_original_text():
    issues = make_issues()
    issue = issues[0]
    decision = Decision(EDIT, "")

    assert decision.replacement(issue) is None
    assert apply_decisions(TEXT, issues, {issue.id: decision}) == TEXT


def test_json_and_csv_reports():
    issues = make_issues()
    decisions = {issues[0].id: Decision(ACCEPT)}
    corrected = apply_decisions(TEXT, issues, decisions)
    report = json.loads(to_json(TEXT, corrected, issues, decisions, "hybrid"))
    assert report["corrected_text"] == corrected
    assert report["summary"] == {"accept": 1, "reject": 0, "edit": 0, "pending": 1, "total": 2}
    rows = list(csv.DictReader(io.StringIO(to_csv(issues, decisions))))
    assert [r["final"] for r in rows] == ["Біздің", "кол"]
