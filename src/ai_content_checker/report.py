"""Human-readable rendering of an :class:`AnalysisReport`."""

from __future__ import annotations

import html
import json

from .results import AnalysisReport

DISCLAIMER = (
    "Heuristic decision support, not proof of authorship. "
    "Always pair with human review."
)


def _bar(value: float, width: int = 20) -> str:
    filled = int(round(value * width))
    return "#" * filled + "-" * (width - filled)


def _ordered(report: AnalysisReport):
    return sorted(report.patterns.values(), key=lambda r: r.ai_score, reverse=True)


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
    for r in _ordered(report):
        lines.append(
            f"{r.name:<24} [{_bar(r.ai_score)}] "
            f"{r.ai_score * 100:5.1f}%  (conf {r.confidence * 100:3.0f}%)"
        )
        lines.append(f"    {r.summary}")
        for ex in r.examples[:4]:
            lines.append(f"      - {ex}")
    lines.append("-" * 60)
    lines.append(f"Note: {DISCLAIMER}")
    return "\n".join(lines)


def render_json(report: AnalysisReport, indent: int = 2) -> str:
    return json.dumps(report.to_dict(), indent=indent)


def render_markdown(report: AnalysisReport) -> str:
    lines: list[str] = []
    lines.append("# AI Content Check")
    lines.append("")
    lines.append(f"- **AI likelihood:** {report.ai_likelihood:.1f}%")
    lines.append(f"- **Confidence:** {report.confidence * 100:.0f}%")
    lines.append(f"- **Verdict:** {report.verdict}")
    lines.append("")
    lines.append("| Detector | AI score | Confidence | Summary |")
    lines.append("| --- | ---: | ---: | --- |")
    for r in _ordered(report):
        summary = r.summary.replace("|", "\\|")
        lines.append(
            f"| `{r.name}` | {r.ai_score * 100:.1f}% | "
            f"{r.confidence * 100:.0f}% | {summary} |"
        )
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    return "\n".join(lines)


def render_html(report: AnalysisReport) -> str:
    def esc(s: str) -> str:
        return html.escape(s)

    rows = []
    for r in _ordered(report):
        pct = r.ai_score * 100
        rows.append(
            "<tr>"
            f"<td><code>{esc(r.name)}</code></td>"
            f'<td class="num">{pct:.1f}%</td>'
            f'<td class="num">{r.confidence * 100:.0f}%</td>'
            f"<td>{esc(r.summary)}</td>"
            "</tr>"
        )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AI Content Check</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;}}
h1{{margin-bottom:.25rem}}
.score{{font-size:2.5rem;font-weight:700}}
table{{border-collapse:collapse;width:100%;margin-top:1rem}}
th,td{{border:1px solid #ddd;padding:.5rem;text-align:left}}
th{{background:#f5f5f5}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.note{{color:#666;font-size:.85rem;margin-top:1rem}}
</style></head><body>
<h1>AI Content Check</h1>
<div class="score">{report.ai_likelihood:.1f}%</div>
<p>Confidence {report.confidence * 100:.0f}% &middot; <strong>{esc(report.verdict)}</strong></p>
<table>
<thead><tr><th>Detector</th><th class="num">AI score</th><th class="num">Confidence</th><th>Summary</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>
<p class="note">{esc(DISCLAIMER)}</p>
</body></html>"""
