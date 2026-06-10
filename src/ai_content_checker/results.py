"""Result containers shared across detectors and the aggregator."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class DetectionResult:
    """Outcome of a single detector.

    Attributes:
        name: Stable identifier for the detector.
        ai_score: 0..1 estimate of how AI-like the signal is (1 = very AI-like).
        confidence: 0..1 estimate of how much weight to give this signal,
            typically driven by sample size (more text -> higher confidence).
        summary: One-line human-readable explanation.
        metrics: Raw numbers behind the score, for transparency/debugging.
        examples: Concrete excerpts illustrating the flagged pattern.
    """

    name: str
    ai_score: float
    confidence: float
    summary: str
    metrics: dict[str, Any] = field(default_factory=dict)
    examples: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisReport:
    """Aggregated result returned by :meth:`AIChecker.analyze`."""

    ai_likelihood: float  # 0..100 percentage
    confidence: float  # 0..1
    verdict: str
    patterns: dict[str, DetectionResult] = field(default_factory=dict)

    # Mapping-style access so callers can do report["repetitive_structures"].
    def __getitem__(self, key: str) -> DetectionResult:
        return self.patterns[key]

    def __contains__(self, key: str) -> bool:
        return key in self.patterns

    def __iter__(self):
        return iter(self.patterns)

    def items(self):
        return self.patterns.items()

    def to_dict(self) -> dict[str, Any]:
        return {
            "ai_likelihood": self.ai_likelihood,
            "confidence": self.confidence,
            "verdict": self.verdict,
            "patterns": {k: v.to_dict() for k, v in self.patterns.items()},
        }
