"""Download open Kazakh text and build the lexicon and the eval source sentences.

Sources (see eval/data/SOURCES.md for licences):
- UD_Kazakh-KTB treebank (CC BY-SA 4.0): ~1,078 clean, human-checked sentences.
- hermitdave/FrequencyWords, Kazakh list from OpenSubtitles 2018 (MIT).

To avoid leaking the answers, the 200 eval sentences are held out: their words
are NOT added to the lexicon from the treebank (they may still appear in the
independent subtitles word list, as in real life).

Usage:  python scripts/build_data.py
The output files are already committed, so you only need this to rebuild them.
"""

from __future__ import annotations

import random
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qsqa.normalize import normalize, tokenize  # noqa: E402

UD_BASE = "https://raw.githubusercontent.com/UniversalDependencies/UD_Kazakh-KTB/master/"
UD_FILES = ["kk_ktb-ud-train.conllu", "kk_ktb-ud-test.conllu"]
FREQ_URL = "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/kk/kk_full.txt"

N_EVAL = 200
SEED = 42
CYRILLIC_WORD = re.compile(r"^[а-яёәғқңөұүһі]+(?:-[а-яёәғқңөұүһі0-9]+)*$")


def fetch(url: str) -> str:
    print(f"downloading {url}")
    with urllib.request.urlopen(url, timeout=60) as resp:
        return resp.read().decode("utf-8")


def ud_sentences(conllu: str) -> list[str]:
    return [line[len("# text = "):].strip() for line in conllu.splitlines() if line.startswith("# text = ")]


def good_eval_sentence(sentence: str) -> bool:
    tokens = tokenize(sentence)
    if not 5 <= len(tokens) <= 25:
        return False
    if re.search(r"[A-Za-z]", sentence):
        return False  # Latin text would confuse the homoglyph metrics
    return True


def main() -> None:
    sentences: list[str] = []
    for name in UD_FILES:
        sentences.extend(ud_sentences(fetch(UD_BASE + name)))
    sentences = list(dict.fromkeys(normalize(s) for s in sentences))  # dedupe, keep order
    print(f"{len(sentences)} unique treebank sentences")

    rng = random.Random(SEED)
    rng.shuffle(sentences)
    eval_pool = [s for s in sentences if good_eval_sentence(s)]
    eval_sentences = eval_pool[:N_EVAL]
    held_out = set(eval_sentences)
    lexicon_sentences = [s for s in sentences if s not in held_out]

    counts: Counter[str] = Counter()
    for s in lexicon_sentences:
        for tok in tokenize(s):
            word = tok.text.lower()
            if CYRILLIC_WORD.match(word):
                counts[word] += 1

    for line in fetch(FREQ_URL).splitlines():
        word, _, freq = line.strip().partition(" ")
        word = normalize(word).lower()
        if CYRILLIC_WORD.match(word) and freq.isdigit():
            counts[word] += int(freq)

    lex_path = ROOT / "data" / "lexicon" / "kk_words.tsv"
    lex_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lex_path, "w", encoding="utf-8") as fh:
        fh.write("# word\tfrequency  (built by scripts/build_data.py, see eval/data/SOURCES.md)\n")
        for word, freq in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            fh.write(f"{word}\t{freq}\n")

    src_path = ROOT / "eval" / "data" / "source_sentences.txt"
    src_path.parent.mkdir(parents=True, exist_ok=True)
    src_path.write_text("\n".join(eval_sentences) + "\n", encoding="utf-8")

    print(f"lexicon: {len(counts)} words -> {lex_path.relative_to(ROOT)}")
    print(f"eval sentences: {len(eval_sentences)} -> {src_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
