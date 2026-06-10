"""ai_content_checker: heuristic detection of AI-generated text.

Example:
    >>> from ai_content_checker import AIChecker
    >>> checker = AIChecker()
    >>> report = checker.analyze("Some text to inspect ...")
    >>> report.ai_likelihood  # 0..100
    >>> report["human_patterns"].summary
"""

from .checker import AIChecker
from .report import render_json, render_text
from .results import AnalysisReport, DetectionResult

__version__ = "0.1.0"

__all__ = [
    "AIChecker",
    "AnalysisReport",
    "DetectionResult",
    "render_text",
    "render_json",
    "__version__",
]
