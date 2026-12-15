"""Step 5 of the pipeline: apply the user's decisions and export the results."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import Issue

ACCEPT, REJECT, EDIT, PENDING = "accept", "reject", "edit", "pending"


@dataclass
class Decision:
    action: str = PENDING  # accept / reject / edit / pending
    value: str = ""  # the replacement text when action == "edit"

    def replacement(self, issue: Issue) -> str | None:
        """The text to put in place of the issue, or None to keep the original."""
        if self.action == ACCEPT:
            return issue.suggestion
        if self.action == EDIT and self.value.strip():
            return self.value.strip()
        return None


def apply_decisions(text: str, issues: list[Issue], decisions: dict[str, Decision]) -> str:
    """Return the corrected text. Only accepted or edited issues change the text."""
    result = text
    # Go from the end so earlier offsets stay valid when lengths change.
    for issue in sorted(issues, key=lambda i: i.start, reverse=True):
        decision = decisions.get(issue.id, Decision())
        new = decision.replacement(issue)
        if new is None:
            continue
        if result[issue.start : issue.end] != issue.original:
            raise ValueError(f"Issue {issue.id} does not match the text; was the text changed?")
        result = result[: issue.start] + new + result[issue.end :]
    return result


def decision_log(issues: list[Issue], decisions: dict[str, Decision]) -> list[dict]:
    rows = []
    for issue in issues:
        d = decisions.get(issue.id, Decision())
        rows.append(
            {
                "id": issue.id,
                "start": issue.start,
                "end": issue.end,
                "original": issue.original,
                "suggestion": issue.suggestion,
                "final": d.replacement(issue) or issue.original,
                "decision": d.action,
                "source": issue.source,
                "rule": issue.rule,
                "confidence": issue.confidence,
                "reason": issue.reason,
            }
        )
    return rows


def to_json(text: str, corrected: str, issues: list[Issue], decisions: dict[str, Decision], mode: str) -> str:
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": mode,
        "original_text": text,
        "corrected_text": corrected,
        "summary": summarize(issues, decisions),
        "changes": decision_log(issues, decisions),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def to_csv(issues: list[Issue], decisions: dict[str, Decision]) -> str:
    rows = decision_log(issues, decisions)
    buf = io.StringIO()
    fields = ["id", "start", "end", "original", "suggestion", "final", "decision", "source", "rule", "confidence", "reason"]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def summarize(issues: list[Issue], decisions: dict[str, Decision]) -> dict[str, int]:
    counts = {ACCEPT: 0, REJECT: 0, EDIT: 0, PENDING: 0}
    for issue in issues:
        counts[decisions.get(issue.id, Decision()).action] += 1
    counts["total"] = len(issues)
    return counts
