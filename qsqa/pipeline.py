"""Glue code: run the chosen mode (baseline / llm / hybrid) over a text."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .detector import check_token
from .lexicon import Lexicon, load_default_lexicon
from .llm_corrector import LLMCorrector, LLMError
from .models import Issue, Token
from .normalize import normalize, tokenize

MODES = ("baseline", "llm", "hybrid")
CHUNK_MAX_TOKENS = 60  # long texts are sent to the LLM in pieces of about this size
KEEP_BASELINE_IF_CONFIDENCE = 0.9  # in hybrid mode, see DECISIONS.md


@dataclass
class AnalysisResult:
    text: str  # the normalized text that issue offsets refer to
    tokens: list[Token]
    issues: list[Issue]
    mode: str  # the mode that actually ran
    warnings: list[str] = field(default_factory=list)


def chunk_tokens(text: str, tokens: list[Token], max_tokens: int = CHUNK_MAX_TOKENS) -> list[list[Token]]:
    """Group tokens into chunks that end at sentence boundaries when possible."""
    chunks: list[list[Token]] = []
    current: list[Token] = []
    for i, tok in enumerate(tokens):
        current.append(tok)
        gap_end = tokens[i + 1].start if i + 1 < len(tokens) else len(text)
        gap = text[tok.end : gap_end]
        sentence_end = any(ch in gap for ch in ".!?\n")
        if len(current) >= max_tokens or (sentence_end and len(current) >= max_tokens // 3):
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    return chunks


def run_llm(text: str, tokens: list[Token], corrector: LLMCorrector, hints: list[Issue] | None) -> list[Issue]:
    """Call the LLM chunk by chunk and map local token indexes back to global ones."""
    issues: list[Issue] = []
    hints_by_index = {h.token_index: h for h in (hints or [])}
    for chunk in chunk_tokens(text, tokens):
        offset = chunk[0].index
        local = [replace(t, index=t.index - offset) for t in chunk]
        local_hints = [
            replace(h, token_index=h.token_index - offset)
            for idx, h in hints_by_index.items()
            if offset <= idx < offset + len(chunk)
        ]
        for issue in corrector.correct(local, local_hints or None):
            issues.append(replace(issue, token_index=issue.token_index + offset))
    return issues


def merge(baseline: list[Issue], llm: list[Issue]) -> list[Issue]:
    """Hybrid rule: the LLM decides, but near-certain baseline findings are kept."""
    by_token = {i.token_index: i for i in llm}
    for issue in baseline:
        if issue.token_index not in by_token and issue.confidence >= KEEP_BASELINE_IF_CONFIDENCE:
            by_token[issue.token_index] = issue
    return sorted(by_token.values(), key=lambda i: i.start)


def analyze(
    raw_text: str,
    mode: str = "baseline",
    lexicon: Lexicon | None = None,
    corrector: LLMCorrector | None = None,
) -> AnalysisResult:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    lexicon = lexicon or load_default_lexicon()
    text = normalize(raw_text)
    tokens = tokenize(text)
    baseline = [i for t in tokens if (i := check_token(t, lexicon)) is not None]

    if mode == "baseline":
        return AnalysisResult(text, tokens, baseline, "baseline")

    corrector = corrector or LLMCorrector(lexicon=lexicon)
    try:
        hints = baseline if mode == "hybrid" else None
        llm_issues = run_llm(text, tokens, corrector, hints)
    except LLMError as exc:
        # Safety net for the demo: never leave the user with nothing.
        return AnalysisResult(text, tokens, baseline, "baseline", [f"LLM unavailable, showing baseline only: {exc}"])

    issues = merge(baseline, llm_issues) if mode == "hybrid" else llm_issues
    return AnalysisResult(text, tokens, issues, mode)
