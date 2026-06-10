from ai_content_checker import AIChecker, render_html, render_markdown


def test_render_markdown(ai_like):
    report = AIChecker().analyze(ai_like)
    md = render_markdown(report)
    assert md.startswith("# AI Content Check")
    assert "AI likelihood" in md
    assert "| Detector |" in md
    # Every detector should appear as a table row.
    for name in report.patterns:
        assert f"`{name}`" in md


def test_render_html_is_escaped_and_complete(ai_like):
    report = AIChecker().analyze(ai_like)
    out = render_html(report)
    assert out.startswith("<!DOCTYPE html>")
    assert "</html>" in out
    assert "<table>" in out
    assert f"{report.ai_likelihood:.1f}%" in out


def test_html_escapes_summary():
    # Craft a report whose summary contains HTML-special chars and ensure escape.
    from ai_content_checker.results import AnalysisReport, DetectionResult

    r = DetectionResult(
        name="x", ai_score=0.5, confidence=0.5, summary="<b>5 < 6 & 7</b>"
    )
    report = AnalysisReport(
        ai_likelihood=50.0, confidence=0.5, verdict="mixed", patterns={"x": r}
    )
    out = render_html(report)
    assert "<b>5 < 6" not in out
    assert "&lt;b&gt;" in out
