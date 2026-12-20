from qsqa.normalize import normalize, tokenize


def test_nfc_joins_combining_marks():
    decomposed = "ӓ"  # "а" + combining diaeresis
    assert normalize(decomposed) == "ӓ"


def test_odd_spaces_are_cleaned():
    assert normalize("бала  барды​") == "бала барды"


def test_tokens_keep_offsets():
    text = "Еуровидениенің 55-ші конкурсы, иә?"
    tokens = tokenize(text)
    assert [t.text for t in tokens] == ["Еуровидениенің", "55-ші", "конкурсы", "иә"]
    for t in tokens:
        assert text[t.start : t.end] == t.text
    assert [t.index for t in tokens] == [0, 1, 2, 3]


def test_mixed_script_word_is_one_token():
    assert [t.text for t in tokenize("Бiздiң 6ала")] == ["Бiздiң", "6ала"]
