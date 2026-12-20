"""Evaluate a system on the synthetic dataset and save the results.

Usage:
  python eval/run_eval.py --split test --system baseline
  python eval/run_eval.py --split test --system hybrid      # needs an API key in .env
  python eval/run_eval.py --split test --system all         # baseline, llm and hybrid
  python eval/run_eval.py --split dev --system llm --limit 10

Results go to eval/results/<split>_<system>.json, and a Markdown table is printed
that you can paste into the README.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qsqa.lexicon import load_default_lexicon  # noqa: E402
from qsqa.llm_corrector import LLMConfig, LLMCorrector, LLMError  # noqa: E402
from qsqa.metrics import Counts, score_sentence, summarize  # noqa: E402
from qsqa.normalize import tokenize  # noqa: E402
from qsqa.pipeline import merge, run_llm  # noqa: E402
from qsqa.detector import check_token  # noqa: E402

DATA = ROOT / "eval" / "data"
RESULTS = ROOT / "eval" / "results"
SYSTEMS = ("baseline", "llm", "hybrid")


def load_split(split: str, limit: int | None) -> list[dict]:
    rows = [json.loads(line) for line in (DATA / f"{split}.jsonl").read_text(encoding="utf-8").splitlines() if line]
    return rows[:limit] if limit else rows


def evaluate(system: str, rows: list[dict], corrector: LLMCorrector | None) -> dict:
    lexicon = load_default_lexicon()
    counts = Counts()
    failures: list[str] = []
    examples: list[dict] = []
    started = time.perf_counter()
    for row in rows:
        text = row["noisy"]
        tokens = tokenize(text)
        baseline = [i for t in tokens if (i := check_token(t, lexicon)) is not None]
        if system == "baseline":
            issues = baseline
        else:
            try:
                llm_issues = run_llm(text, tokens, corrector, baseline if system == "hybrid" else None)
            except LLMError as exc:
                # Count a failed call as "no corrections" so failures hurt the score honestly.
                failures.append(f"{row['id']}: {exc}"[:200])
                llm_issues = []
            issues = merge(baseline, llm_issues) if system == "hybrid" else llm_issues
        score_sentence(counts, row, issues)
        examples.append(
            {
                "id": row["id"],
                "noisy": text,
                "clean": row["clean"],
                "predicted": [{"index": i.token_index, "original": i.original, "suggestion": i.suggestion, "source": i.source} for i in issues],
                "gold": [{"index": e["token_index"], "wrong": e["wrong"], "right": e["right"], "type": e["type"]} for e in row["errors"]],
            }
        )
    result = {"system": system, "metrics": summarize(counts), "seconds": round(time.perf_counter() - started, 2)}
    if corrector is not None:
        s = corrector.stats
        result["llm"] = {
            "model": corrector.config.model,
            "calls": s.calls,
            "cache_hits": s.cache_hits,
            "tool_calls": s.tool_calls,
            "prompt_tokens": s.prompt_tokens,
            "completion_tokens": s.completion_tokens,
            "llm_seconds": round(s.seconds, 2),
            "failed_sentences": len(failures),
            "failures": failures[:20],
        }
    result["examples"] = examples
    return result


def markdown_table(results: list[dict]) -> str:
    cols = [
        ("detection_precision", "Precision"),
        ("detection_recall", "Recall"),
        ("detection_f1", "F1"),
        ("correction_accuracy", "Correction acc."),
        ("end_to_end_fix_rate", "Errors fixed"),
        ("sentence_exact_match", "Exact match"),
        ("over_correction_rate", "Over-correction"),
    ]
    lines = ["| System | " + " | ".join(c[1] for c in cols) + " |", "| --- |" + " --- |" * len(cols)]
    for r in results:
        m = r["metrics"]
        lines.append(f"| {r['system']} | " + " | ".join(f"{m[k]:.3f}" for k, _ in cols) + " |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    parser.add_argument("--system", choices=SYSTEMS + ("all",), default="baseline")
    parser.add_argument("--limit", type=int, default=None, help="only the first N sentences (quick runs)")
    parser.add_argument("--no-cache", action="store_true", help="ignore cached LLM answers")
    args = parser.parse_args()

    rows = load_split(args.split, args.limit)
    systems = SYSTEMS if args.system == "all" else (args.system,)
    config = LLMConfig.from_env()
    results = []
    for system in systems:
        corrector = None
        if system != "baseline":
            if not config.available:
                print(f"Skipping '{system}': no LLM API key (see .env.example).")
                continue
            corrector = LLMCorrector(config=config, use_cache=not args.no_cache)
        result = evaluate(system, rows, corrector)
        result.update({"split": args.split, "n_sentences": len(rows), "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        RESULTS.mkdir(parents=True, exist_ok=True)
        suffix = f"_limit{args.limit}" if args.limit else ""
        out = RESULTS / f"{args.split}_{system}{suffix}.json"
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{system}: saved {out.relative_to(ROOT)}")
        print(json.dumps({k: v for k, v in result.items() if k not in ("examples",)}, ensure_ascii=False, indent=2))
        results.append(result)

    if results:
        print()
        print(f"Results on {args.split} ({len(rows)} sentences):")
        print(markdown_table(results))


if __name__ == "__main__":
    main()
