from qsqa.detector import detect, kazakh_variants
from qsqa.homoglyphs import to_cyrillic


def by_original(issues):
    return {i.original: i for i in issues}


def test_latin_letters_inside_cyrillic_word(lexicon):
    issues = by_original(detect("Бiздiң елде", lexicon))
    assert issues["Бiздiң"].suggestion == "Біздің"
    assert issues["Бiздiң"].rule == "mixed_script"
    assert "елде" not in issues


def test_latin_a_inside_kazakh_word_is_detected(lexicon):
    issues = by_original(detect("қaзақ", lexicon))
    assert issues["қaзақ"].suggestion == "қазақ"
    assert issues["қaзақ"].rule == "mixed_script"


def test_lost_kazakh_letters_are_restored(lexicon):
    issues = by_original(detect("Казакстан осы онірдегі бейбітшілікті колдайды.", lexicon))
    assert issues["Казакстан"].suggestion == "Қазақстан"  # two letters restored, case kept
    assert issues["онірдегі"].suggestion == "өңірдегі"
    assert issues["колдайды"].suggestion == "қолдайды"
    assert issues["колдайды"].rule == "kazakh_letter"


def test_digit_and_latin_word(lexicon):
    issues = by_original(detect("Kepek 6ала мeктепке барды", lexicon))
    assert issues["Kepek"].suggestion == "Керек"
    assert issues["6ала"].suggestion == "бала"
    assert issues["мeктепке"].suggestion == "мектепке"


def test_correct_text_has_no_issues(lexicon):
    assert detect("Біздің елде сізге ерекше керек", lexicon) == []


def test_numbers_and_foreign_words_are_left_alone(lexicon):
    assert detect("2010 жылы Google 55-ші", lexicon) == []


def test_real_word_error_is_not_flagged_by_baseline(lexicon):
    # "кол" is in the lexicon, so the rules cannot know that "қол" was meant.
    # This is exactly the gap the LLM is supposed to fill.
    assert detect("кол", lexicon) == []


def test_variants_sorted_by_frequency(lexicon):
    assert kazakh_variants("улкен", lexicon) == ["үлкен", "ұлкен"]


def test_digit_case_follows_word():
    assert to_cyrillic("б0лды") == "болды"
    assert to_cyrillic("0рал") == "Орал"


def test_issue_offsets_match_text(lexicon):
    text = "Бiздiң елде Kepek"
    for issue in detect(text, lexicon):
        assert text[issue.start : issue.end] == issue.original
