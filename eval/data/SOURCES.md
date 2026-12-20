# Data sources

| File | Built from | Licence |
| --- | --- | --- |
| `eval/data/source_sentences.txt` | 200 sentences held out from [UD_Kazakh-KTB](https://github.com/UniversalDependencies/UD_Kazakh-KTB) (`kk_ktb-ud-train.conllu`, `kk_ktb-ud-test.conllu`), filtered to 5–25 tokens and no Latin letters | CC BY-SA 4.0 |
| `eval/data/dev.jsonl`, `eval/data/test.jsonl` | `source_sentences.txt` + synthetic errors from `eval/make_dataset.py --seed 42` | CC BY-SA 4.0 (derived) |
| `data/lexicon/kk_words.tsv` | Word counts from the other 878 UD_Kazakh-KTB sentences + the Kazakh list of [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords) (`content/2018/kk/kk_full.txt`, from OpenSubtitles 2018) | CC BY-SA 4.0 / MIT |
| `data/samples/sample_ocr.txt` | Five noisy sentences from `dev.jsonl` | CC BY-SA 4.0 (derived) |

The eval sentences are excluded from the treebank part of the lexicon, so the baseline is not
tested on words it was guaranteed to know.

Rebuild everything with:

```bash
python scripts/build_data.py
python eval/make_dataset.py --seed 42
```
