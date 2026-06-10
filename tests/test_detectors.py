import pytest

from ai_content_checker import detectors
from ai_content_checker.results import DetectionResult

ALL = [
    detectors.detect_repetition,
    detectors.analyze_sentence_structure,
    detectors.check_keyword_usage,
    detectors.check_transitions,
    detectors.verify_human_traits,
    detectors.analyze_paraphrasing,
    detectors.analyze_structure,
    detectors.analyze_context,
]


@pytest.mark.parametrize("fn", ALL)
def test_detectors_return_valid_result_on_empty(fn):
    r = fn("", None)
    assert isinstance(r, DetectionResult)
    assert 0.0 <= r.ai_score <= 1.0
    assert 0.0 <= r.confidence <= 1.0


@pytest.mark.parametrize("fn", ALL)
def test_detectors_dont_crash_on_short_text(fn):
    r = fn("Hi there.", None)
    assert 0.0 <= r.ai_score <= 1.0


def test_repetition_flags_repeated_openings():
    text = (
        "The system is fast. The system is reliable. The system is scalable. "
        "The system is secure. The system is modern."
    )
    r = detectors.detect_repetition(text)
    assert r.ai_score > 0.3
    assert r.metrics["opening_repeat_ratio"] > 0.5


def test_keyword_detector_flags_ai_vocab(ai_like, human_like):
    ai = detectors.check_keyword_usage(ai_like)
    human = detectors.check_keyword_usage(human_like)
    assert ai.ai_score > human.ai_score
    assert ai.metrics["favored_word_count"] > 0


def test_transition_detector_flags_connectors(ai_like, human_like):
    ai = detectors.check_transitions(ai_like)
    human = detectors.check_transitions(human_like)
    assert ai.ai_score > human.ai_score


def test_human_traits_higher_ai_score_for_formal(ai_like, human_like):
    ai = detectors.verify_human_traits(ai_like)
    human = detectors.verify_human_traits(human_like)
    assert ai.ai_score > human.ai_score
    assert human.metrics["contractions"] > 0


def test_paraphrasing_detects_reuse():
    base = (
        "Machine learning models require large amounts of high quality training "
        "data to achieve strong generalization performance on unseen examples. "
        "Without sufficient data the model will tend to overfit and fail badly "
        "when deployed against new and previously unseen real world inputs."
    )
    refs = [base]
    r = detectors.analyze_paraphrasing(base, refs)
    assert r.metrics["ngram_reuse_ratio"] > 0.5
    assert r.ai_score > 0.3


def test_contextual_flags_unsupported_specifics():
    text = (
        "Studies show that 73.4% of all users improved their scores. Another "
        "report found 1,234,567 downloads in a single month. Research from the "
        "team (Smith, 2021) confirms the 8.5 multiplier effect across every "
        "single measured cohort without any exception anywhere in the dataset."
    )
    r = detectors.analyze_context(text)
    assert r.metrics["statistic_count"] >= 2
    assert r.metrics["citation_count"] >= 1
