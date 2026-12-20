"""Step 3 of the pipeline: the LLM context-aware corrector.

It works with any OpenAI-compatible chat API (OpenRouter, OpenAI, a local
Ollama/LM Studio server, ...). Configuration comes from environment variables
(see .env.example); the API key is never stored in the repo.

The model sees the numbered tokens of one text (and, in hybrid mode, the
baseline's findings) and answers with JSON. It can call two tools that read
our lexicon, so its suggestions are grounded in real word forms.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .detector import kazakh_variants
from .lexicon import Lexicon, load_default_lexicon
from .models import Issue, Token
from .prompts import PROMPT_VERSION, SYSTEM_PROMPT, TOOLS, build_user_prompt

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openrouter/free"  # OpenRouter router that picks a free model
CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "llm"
MAX_TOOL_ROUNDS = 4


class LLMError(RuntimeError):
    """The LLM call failed or returned something we cannot use."""


@dataclass
class LLMConfig:
    api_key: str | None
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL
    use_tools: bool = True
    temperature: float = 0.0

    @classmethod
    def from_env(cls) -> "LLMConfig":
        _load_dotenv()
        key = (
            os.getenv("QSQA_LLM_API_KEY")
            or os.getenv("OPENROUTER_API_KEY")
            or os.getenv("OPENAI_API_KEY")
        )
        return cls(
            api_key=key or None,
            base_url=os.getenv("QSQA_LLM_BASE_URL", DEFAULT_BASE_URL),
            model=os.getenv("QSQA_LLM_MODEL", DEFAULT_MODEL),
            use_tools=os.getenv("QSQA_LLM_USE_TOOLS", "1") != "0",
        )

    @property
    def available(self) -> bool:
        return bool(self.api_key)


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:  # python-dotenv is optional
        return
    load_dotenv()


@dataclass
class CallStats:
    """Numbers the eval script reports: how many calls, how long, how many tokens."""

    calls: int = 0
    cache_hits: int = 0
    seconds: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: int = 0
    failures: int = 0
    errors: list[str] = field(default_factory=list)


class LLMCorrector:
    def __init__(
        self,
        config: LLMConfig | None = None,
        lexicon: Lexicon | None = None,
        client: Any = None,
        use_cache: bool = True,
    ):
        self.config = config or LLMConfig.from_env()
        self.lexicon = lexicon or load_default_lexicon()
        self.use_cache = use_cache
        self.stats = CallStats()
        self._client = client  # tests pass a fake client here

    # ----- public API -----------------------------------------------------

    def correct(self, tokens: list[Token], hints: list[Issue] | None = None) -> list[Issue]:
        """Ask the LLM for corrections of these tokens. Raises LLMError on failure."""
        words = [t.text for t in tokens]
        if not words:
            return []
        hint_dicts = [
            {"token_index": h.token_index, "original": h.original, "candidates": h.candidates, "reason": h.reason}
            for h in (hints or [])
        ]
        user_prompt = build_user_prompt(words, hint_dicts)
        content = self._cached_call(user_prompt)
        return self._parse(content, tokens)

    # ----- LLM call with tool loop and cache ------------------------------

    def _cache_path(self, user_prompt: str) -> Path:
        key = json.dumps([PROMPT_VERSION, self.config.model, self.config.use_tools, user_prompt], ensure_ascii=False)
        return CACHE_DIR / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".json")

    def _cached_call(self, user_prompt: str) -> str:
        path = self._cache_path(user_prompt)
        if self.use_cache and path.exists():
            self.stats.cache_hits += 1
            return json.loads(path.read_text(encoding="utf-8"))["content"]
        content = self._call(user_prompt)
        if self.use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"content": content}, ensure_ascii=False), encoding="utf-8")
        return content

    def _get_client(self):
        if self._client is None:
            if not self.config.available:
                raise LLMError("No API key set. Copy .env.example to .env and add QSQA_LLM_API_KEY.")
            from openai import OpenAI

            self._client = OpenAI(api_key=self.config.api_key, base_url=self.config.base_url)
        return self._client

    def _call(self, user_prompt: str) -> str:
        client = self._get_client()
        messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
        started = time.perf_counter()
        try:
            use_tools = self.config.use_tools
            for round_no in range(MAX_TOOL_ROUNDS + 1):
                kwargs = dict(model=self.config.model, messages=messages, temperature=self.config.temperature)
                if use_tools:
                    kwargs["tools"] = TOOLS
                try:
                    response = client.chat.completions.create(**kwargs)
                except Exception as exc:  # some free models reject the tools parameter
                    if use_tools and "tool" in str(exc).lower():
                        use_tools = False
                        continue
                    raise
                self.stats.calls += 1
                self._count_usage(response)
                message = response.choices[0].message
                tool_calls = getattr(message, "tool_calls", None) or []
                if not tool_calls:
                    return message.content or ""
                messages.append(
                    {
                        "role": "assistant",
                        "content": message.content or "",
                        "tool_calls": [
                            {"id": tc.id, "type": "function",
                             "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                            for tc in tool_calls
                        ],
                    }
                )
                for tc in tool_calls:
                    self.stats.tool_calls += 1
                    result = self.run_tool(tc.function.name, tc.function.arguments)
                    messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result, ensure_ascii=False)})
                # After the last allowed round, ask for the final answer without tools.
                if round_no == MAX_TOOL_ROUNDS - 1:
                    use_tools = False
            raise LLMError("The model kept calling tools and never answered.")
        except LLMError:
            self.stats.failures += 1
            raise
        except Exception as exc:
            self.stats.failures += 1
            self.stats.errors.append(str(exc)[:200])
            raise LLMError(f"LLM request failed: {exc}") from exc
        finally:
            self.stats.seconds += time.perf_counter() - started

    def _count_usage(self, response) -> None:
        usage = getattr(response, "usage", None)
        if usage is not None:
            self.stats.prompt_tokens += getattr(usage, "prompt_tokens", 0) or 0
            self.stats.completion_tokens += getattr(usage, "completion_tokens", 0) or 0

    # ----- tools the model can call ---------------------------------------

    def run_tool(self, name: str, arguments: str | dict) -> dict:
        try:
            args = json.loads(arguments) if isinstance(arguments, str) else dict(arguments)
        except json.JSONDecodeError:
            return {"error": "arguments were not valid JSON"}
        word = str(args.get("word", "")).strip()
        if name == "lookup_word":
            return {"word": word, "in_lexicon": word in self.lexicon, "frequency": self.lexicon.freq(word)}
        if name == "kazakh_variants":
            return {"word": word, "variants": kazakh_variants(word, self.lexicon)}
        return {"error": f"unknown tool {name}"}

    # ----- parse and validate the model's answer --------------------------

    def _parse(self, content: str, tokens: list[Token]) -> list[Issue]:
        data = extract_json(content)
        if not isinstance(data, dict) or not isinstance(data.get("corrections"), list):
            self.stats.failures += 1
            raise LLMError(f"LLM answer is not the expected JSON: {content[:200]!r}")
        issues: dict[int, Issue] = {}
        for item in data["corrections"]:
            issue = self._to_issue(item, tokens)
            if issue is not None:
                issues[issue.token_index] = issue  # one issue per token
        return sorted(issues.values(), key=lambda i: i.start)

    def _to_issue(self, item: Any, tokens: list[Token]) -> Issue | None:
        if not isinstance(item, dict):
            return None
        try:
            index = int(item.get("index"))
        except (TypeError, ValueError):
            return None
        suggestion = str(item.get("suggestion", "")).strip()
        if not 0 <= index < len(tokens) or not suggestion:
            return None
        token = tokens[index]
        if suggestion == token.text or " " in suggestion:
            return None  # no change, or the model tried to split words
        if abs(len(suggestion) - len(token.text)) > 1:
            return None  # OCR character errors keep the word length; this is a rewrite
        try:
            confidence = float(item.get("confidence", 0.7))
        except (TypeError, ValueError):
            confidence = 0.7
        return Issue(
            token_index=index,
            start=token.start,
            end=token.end,
            original=token.text,
            suggestion=suggestion,
            candidates=[suggestion],
            rule="llm",
            source="llm",
            confidence=round(max(0.0, min(1.0, confidence)), 2),
            reason=str(item.get("reason", ""))[:200],
        )


def extract_json(content: str) -> Any:
    """Pull the JSON object out of a model answer (handles ```json fences and extra text)."""
    if not content:
        return None
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip())
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None
