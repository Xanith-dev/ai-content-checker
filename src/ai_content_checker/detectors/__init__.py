"""Individual pattern detectors.

Each detector is a pure function ``(text, reference_texts) -> DetectionResult``.
They never raise on empty/odd input; instead they return a low-confidence
neutral result so the aggregator stays robust.
"""

from .contextual import analyze_context
from .human_traits import verify_human_traits
from .keywords import check_keyword_usage
from .paraphrasing import analyze_paraphrasing
from .repetition import detect_repetition
from .sentence_structure import analyze_sentence_structure
from .structural import analyze_structure
from .transitions import check_transitions

__all__ = [
    "detect_repetition",
    "analyze_sentence_structure",
    "check_keyword_usage",
    "check_transitions",
    "verify_human_traits",
    "analyze_paraphrasing",
    "analyze_structure",
    "analyze_context",
]
