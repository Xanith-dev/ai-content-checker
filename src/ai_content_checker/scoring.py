"""Aggregate per-detector results into an overall AI-likelihood score."""

from __future__ import annotations

from .results import AnalysisReport, DetectionResult
from .text_utils import clamp

# Relative importance of each detector in the final score. These are heuristic
# priors, not learned weights; tune for your domain.
DEFAULT_WEIGHTS: dict[str, float] = {
    "repetitive_structures": 1.0,
    "sentence_complexity": 1.2,
    "keyword_frequency": 1.1,
    "transition_analysis": 1.0,
    "human_patterns": 1.3,
    "paraphrasing": 0.9,
    "structural_uniformity": 0.8,
    "contextual_consistency": 0.7,
}


def _verdict(pct: float, confidence: float) -> str:
    if confidence < 0.3:
        return "inconclusive (insufficient text)"
    if pct >= 75:
        return "very likely AI-generated"
    if pct >= 55:
        return "likely AI-generated"
    if pct >= 40:
        return "mixed / uncertain"
    if pct >= 25:
        return "likely human-written"
    return "very likely human-written"


def aggregate(
    patterns: dict[str, DetectionResult],
    weights: dict[str, float] | None = None,
) -> AnalysisReport:
    weights = weights or DEFAULT_WEIGHTS
    weighted_sum = 0.0
    weight_total = 0.0
    confidence_sum = 0.0
    confidence_count = 0

    for name, result in patterns.items():
        w = weights.get(name, 1.0) * max(result.confidence, 1e-6)
        weighted_sum += result.ai_score * w
        weight_total += w
        confidence_sum += result.confidence
        confidence_count += 1

    raw = weighted_sum / weight_total if weight_total else 0.0
    pct = round(clamp(raw) * 100, 1)
    confidence = round(
        confidence_sum / confidence_count if confidence_count else 0.0, 3
    )

    return AnalysisReport(
        ai_likelihood=pct,
        confidence=confidence,
        verdict=_verdict(pct, confidence),
        patterns=patterns,
    )
