"""Human-readable rendering of an :class:`AnalysisReport`."""

from __future__ import annotations

import json

from .results import AnalysisReport


def _bar(value: float, width: int = 20) -> str:
    filled = int(round(value * width))
    return "#" * filled + "-" * (width - filled)


def render_text(report: AnalysisReport) -> str:
    lines: list[str] = []
    lines.append("=" * 60)
    lines.append("AI CONTENT CHECK")
    lines.append("=" * 60)
    lines.append(f"AI likelihood : {report.ai_likelihood:.1f}%")
    lines.append(f"Confidence    : {report.confidence * 100:.0f}%")
    lines.append(f"Verdict       : {report.verdict}")
    lines.append("")
    lines.append("Pattern breakdown:")
    lines.append("-" * 60)

    # Sort most AI-like first for quick scanning.
    ordered = sorted(
        report.patterns.values(), key=lambda r: r.ai_score, reverse=True
    )
    for r in ordered:
        lines.append(
            f"{r.name:<24} [{_bar(r.ai_score)}] "
            f"{r.ai_score * 100:5.1f}%  (conf {r.confidence * 100:3.0f}%)"
        )
        lines.append(f"    {r.summary}")
        for ex in r.examples[:4]:
            lines.append(f"      - {ex}")
    lines.append("-" * 60)
    lines.append(
        "Note: heuristic decision support, not proof of authorship. "
        "Always pair with human review."
    )
    return "\n".join(lines)


def render_json(report: AnalysisReport, indent: int = 2) -> str:
    return json.dumps(report.to_dict(), indent=indent)
