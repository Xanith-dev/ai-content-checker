from ai_content_checker import flag_sentences
from ai_content_checker.highlight import (
    FlaggedSpan,
    render_spans_html,
    render_spans_markdown,
    render_spans_text,
)


def test_flag_sentences_finds_formulaic(ai_like):
    spans = flag_sentences(ai_like)
    assert spans
    assert all(isinstance(s, FlaggedSpan) for s in spans)
    # Sorted by score descending.
    scores = [s.score for s in spans]
    assert scores == sorted(scores, reverse=True)
    # Top span should cite a concrete reason.
    assert spans[0].reasons


def test_flag_sentences_offsets_are_valid(ai_like):
    spans = flag_sentences(ai_like)
    norm = ai_like.replace("\r\n", "\n")
    for s in spans:
        assert 0 <= s.start <= s.end <= len(norm)
        # The recorded text should match the slice at the offsets.
        assert norm[s.start : s.end] == s.text


def test_flag_sentences_respects_top_n_and_threshold(ai_like):
    assert len(flag_sentences(ai_like, top_n=2)) <= 2
    # An impossible threshold yields nothing.
    assert flag_sentences(ai_like, min_score=1.1) == []


def test_human_text_flags_little(human_like):
    spans = flag_sentences(human_like)
    assert len(spans) <= 1


def test_renderers_handle_empty():
    assert "none" in render_spans_text([]).lower()
    assert "None above threshold" in render_spans_markdown([])
    assert "None above threshold" in render_spans_html([])


def test_renderers_with_spans(ai_like):
    spans = flag_sentences(ai_like)
    assert "Flagged sections" in render_spans_text(spans)
    assert "| Score |" in render_spans_markdown(spans)
    assert "<table>" in render_spans_html(spans)


def test_html_renderer_escapes():
    span = FlaggedSpan(text="<x> & 'y'", start=0, end=9, score=0.9, reasons=["<b>"])
    out = render_spans_html([span])
    assert "<x>" not in out
    assert "&lt;x&gt;" in out
