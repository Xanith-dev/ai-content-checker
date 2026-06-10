import pytest

from ai_content_checker import AIChecker, AnalysisReport
from ai_content_checker.results import DetectionResult


def test_analyze_returns_report(ai_like):
    report = AIChecker().analyze(ai_like)
    assert isinstance(report, AnalysisReport)
    assert 0.0 <= report.ai_likelihood <= 100.0
    assert 0.0 <= report.confidence <= 1.0
    assert report.verdict


def test_all_patterns_present(ai_like):
    report = AIChecker().analyze(ai_like)
    expected = {
        "repetitive_structures",
        "sentence_complexity",
        "keyword_frequency",
        "transition_analysis",
        "human_patterns",
        "paraphrasing",
        "structural_uniformity",
        "contextual_consistency",
    }
    assert set(report.patterns) == expected
    for v in report.patterns.values():
        assert isinstance(v, DetectionResult)


def test_ai_like_scores_higher_than_human(ai_like, human_like):
    checker = AIChecker()
    ai = checker.analyze(ai_like)
    human = checker.analyze(human_like)
    assert ai.ai_likelihood > human.ai_likelihood
    # The contrast should be meaningful, not marginal.
    assert ai.ai_likelihood - human.ai_likelihood > 15


def test_mapping_access(ai_like):
    report = AIChecker().analyze(ai_like)
    assert "human_patterns" in report
    assert report["human_patterns"].name == "human_patterns"
    assert dict(report.items())


def test_to_dict_is_json_serializable(ai_like):
    import json

    report = AIChecker().analyze(ai_like)
    json.dumps(report.to_dict())


def test_analyze_rejects_non_string():
    with pytest.raises(TypeError):
        AIChecker().analyze(123)  # type: ignore[arg-type]


def test_custom_weights_change_score(ai_like):
    only_human = {k: 0.0 for k in AIChecker().patterns}
    only_human["human_patterns"] = 1.0
    weighted = AIChecker(weights=only_human).analyze(ai_like)
    default = AIChecker().analyze(ai_like)
    assert weighted.ai_likelihood != default.ai_likelihood


def test_empty_text_is_low_confidence():
    report = AIChecker().analyze("")
    assert report.confidence < 0.3
    assert "inconclusive" in report.verdict
