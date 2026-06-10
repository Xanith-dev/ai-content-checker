from ai_content_checker import text_utils as tu


def test_split_sentences_basic():
    s = tu.split_sentences("Hello world. How are you? I am fine!")
    assert s == ["Hello world.", "How are you?", "I am fine!"]


def test_split_sentences_handles_wrapped_lines():
    text = "This is one\nsentence that wraps.\n\nSecond paragraph here."
    sents = tu.split_sentences(text)
    assert any("wraps" in x for x in sents)
    assert any("Second paragraph" in x for x in sents)


def test_split_sentences_empty():
    assert tu.split_sentences("   ") == []


def test_split_paragraphs():
    paras = tu.split_paragraphs("a b c\n\nd e f\n\n\ng h")
    assert paras == ["a b c", "d e f", "g h"]


def test_tokenize_and_content_words():
    toks = tu.tokenize("The Quick, brown FOX!")
    assert toks == ["the", "quick", "brown", "fox"]
    assert "the" not in tu.content_words(toks)
    assert "quick" in tu.content_words(toks)


def test_ngrams():
    assert tu.ngrams(["a", "b", "c"], 2) == [("a", "b"), ("b", "c")]
    assert tu.ngrams(["a"], 2) == []
    assert tu.ngrams([], 3) == []


def test_count_syllables():
    assert tu.count_syllables("cat") == 1
    assert tu.count_syllables("apple") >= 2
    assert tu.count_syllables("") == 0


def test_stats_helpers():
    assert tu.mean([2, 4]) == 3
    assert tu.stdev([2, 2, 2]) == 0
    assert tu.coefficient_of_variation([0, 0]) == 0.0
    assert tu.clamp(1.5) == 1.0
    assert tu.clamp(-0.2) == 0.0


def test_jaccard():
    assert tu.jaccard({1, 2}, {2, 3}) == 1 / 3
    assert tu.jaccard(set(), set()) == 0.0
