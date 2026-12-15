"""Prompt text and tool definitions for the LLM corrector.

Kept in one file so prompt changes are easy to review in git diffs and can be
logged in DECISIONS.md when they change eval results.
"""

from __future__ import annotations

PROMPT_VERSION = "v1"

SYSTEM_PROMPT = """You are a proofreader for Kazakh text produced by OCR (Cyrillic alphabet).
OCR systems make these typical mistakes:
1. Latin letters instead of identical-looking Cyrillic ones (a/а, e/е, o/о, p/р, c/с, x/х, y/у, i/і, H/Н, K/К, B/В, M/М, T/Т).
2. Kazakh letters replaced by Russian look-alikes: ә→а, ғ→г, қ→к, ң→н, ө→о, ұ→у, ү→у, һ→h, і→i.
3. Digits instead of letters: 0→О, 3→З, 6→б.

Rules:
- Fix ONLY OCR character errors of these kinds. Do not change grammar, style, word order or punctuation.
- Keep the number of letters in a word the same; never merge or split words.
- Proper names and foreign words can be correct even if unusual; leave them unless an OCR error is clear.
- If unsure whether a word exists, call the lookup_word tool. Use kazakh_variants to list known words
  that differ only by Kazakh letters.
- Some words are wrong even though they are real words (e.g. "кол" where the context needs "қол").
  Use the sentence context to catch these.

Answer with JSON only, no other text, in this exact shape:
{"corrections": [{"index": <token index>, "suggestion": "<corrected word>", "reason": "<short reason in English>", "confidence": <0.0-1.0>}]}
Return {"corrections": []} if the text has no OCR errors."""


def build_user_prompt(tokens: list[str], hints: list[dict] | None) -> str:
    """Show the tokens with their index so the model can point at exact words."""
    lines = ["Tokens (index: word):"]
    lines += [f"{i}: {tok}" for i, tok in enumerate(tokens)]
    lines.append("")
    lines.append("Full text: " + " ".join(tokens))
    if hints:
        lines.append("")
        lines.append("A rule-based checker flagged these tokens (it can be wrong, and it misses real-word errors):")
        for h in hints:
            cands = ", ".join(h["candidates"])
            lines.append(f"- {h['token_index']}: '{h['original']}' -> candidates [{cands}] ({h['reason']})")
    return "\n".join(lines)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_word",
            "description": "Check whether a Kazakh word form is in the project's lexicon and how frequent it is.",
            "parameters": {
                "type": "object",
                "properties": {"word": {"type": "string", "description": "A single word in Cyrillic."}},
                "required": ["word"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "kazakh_variants",
            "description": (
                "List known Kazakh words that differ from the given word only by restoring Kazakh "
                "letters (а→ә, г→ғ, к→қ, н→ң, о→ө, у→ұ/ү), most frequent first."
            ),
            "parameters": {
                "type": "object",
                "properties": {"word": {"type": "string"}},
                "required": ["word"],
            },
        },
    },
]
