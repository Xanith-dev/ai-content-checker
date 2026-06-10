"""The :class:`AIChecker` orchestrator.

Mirrors the originally requested interface: a ``patterns`` registry mapping a
name to an analyzer, plus ``analyze(text, reference_texts=None)`` that runs each
analyzer and aggregates the results into a single report.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from . import detectors
from .results import AnalysisReport, DetectionResult
from .scoring import DEFAULT_WEIGHTS, aggregate

Analyzer = Callable[[str, "Sequence[str] | None"], DetectionResult]


class AIChecker:
    """Detect AI-generated text via an ensemble of heuristic detectors.

    The detectors are heuristics, not a trained classifier: they surface
    *signals* (uniform burstiness, formulaic transitions, missing human
    markers, cross-document reuse, ...) and combine them into a single
    confidence-weighted likelihood. Treat the output as decision support for a
    human reviewer, never as definitive proof of authorship.
    """

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        self.weights = dict(weights) if weights else dict(DEFAULT_WEIGHTS)
        self.patterns: dict[str, Analyzer] = {
            "repetitive_structures": detectors.detect_repetition,
            "sentence_complexity": detectors.analyze_sentence_structure,
            "keyword_frequency": detectors.check_keyword_usage,
            "transition_analysis": detectors.check_transitions,
            "human_patterns": detectors.verify_human_traits,
            "paraphrasing": detectors.analyze_paraphrasing,
            "structural_uniformity": detectors.analyze_structure,
            "contextual_consistency": detectors.analyze_context,
        }

    def run_detectors(
        self,
        text: str,
        reference_texts: Sequence[str] | None = None,
    ) -> dict[str, DetectionResult]:
        """Run every registered detector and return the raw results dict."""
        results: dict[str, DetectionResult] = {}
        for name, analyzer in self.patterns.items():
            results[name] = analyzer(text, reference_texts)
        return results

    def analyze(
        self,
        text: str,
        reference_texts: Sequence[str] | None = None,
    ) -> AnalysisReport:
        """Analyze ``text`` and return an aggregated :class:`AnalysisReport`.

        Args:
            text: The document to inspect.
            reference_texts: Optional corpus used for paraphrasing/cross-document
                reuse and author-consistency checks (e.g. the author's prior
                writing or other submissions).
        """
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        patterns = self.run_detectors(text, reference_texts)
        return aggregate(patterns, self.weights)
