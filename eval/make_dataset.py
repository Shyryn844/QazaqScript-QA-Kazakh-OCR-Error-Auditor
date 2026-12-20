"""Build the synthetic eval dataset from clean sentences.

Input : eval/data/source_sentences.txt  (one clean Kazakh sentence per line)
Output: eval/data/dev.jsonl   (first 50 sentences, for tuning prompts/rules)
        eval/data/test.jsonl  (remaining sentences, for the final numbers only)

Usage:  python eval/make_dataset.py --seed 42
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qsqa.injector import make_example  # noqa: E402

DATA = ROOT / "eval" / "data"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dev-size", type=int, default=50)
    parser.add_argument("--source", type=Path, default=DATA / "source_sentences.txt")
    args = parser.parse_args()

    sentences = [s.strip() for s in args.source.read_text(encoding="utf-8").splitlines() if s.strip()]
    rng = random.Random(args.seed)
    examples = [make_example(f"s{i:03d}", s, rng) for i, s in enumerate(sentences)]

    splits = {"dev": examples[: args.dev_size], "test": examples[args.dev_size :]}
    for name, rows in splits.items():
        path = DATA / f"{name}.jsonl"
        with open(path, "w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        types = Counter(e["type"] for r in rows for e in r["errors"])
        clean = sum(1 for r in rows if not r["errors"])
        print(f"{name}: {len(rows)} sentences, {sum(types.values())} errors {dict(types)}, {clean} clean sentences -> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
