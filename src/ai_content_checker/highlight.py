"""Locate the most AI-like sentences within a document.

This complements the document-level score by pointing a reviewer at *specific
passages*. Each sentence gets a lightweight per-sentence score with the reasons
behind it and character offsets into the (newline-normalized) text.

As everywhere in this package, these are heuristics meant to focus human
attention, not to prove a passage was machine-written.
"""

from __future__ import annotations

import html as _html
import re
from dataclasses import asdict, dataclass
from typing import Any

from .text_utils import (
    _SENTENCE_SPLIT,
    AI_FAVORED_WORDS,
    CONTRACTION,
    FIRST_PERSON,
    HEDGE_WORDS,
    TRANSITION_PHRASES,
    TRANSITION_WORDS,
    clamp,
    normalize,
    tokenize,
)

_WS = re.compile(r"\s+")


def _snippet(text: str, limit: int = 100) -> str:
    collapsed = _WS.sub(" ", text).strip()
    return collapsed if len(collapsed) <= limit else collapsed[: limit - 3] + "..."


@dataclass
class FlaggedSpan:
    text: str
    start: int
    end: int
    score: float  # 0..1, higher = more AI-like
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sentence_spans(text: str) -> tuple[str, list[tuple[str, int, int]]]:
    """Split into sentences while keeping exact char offsets into ``norm``.

    Unlike :func:`text_utils.split_sentences`, this preserves the original
    substring (including internal whitespace) so ``norm[start:end] == sent``.
    """
    norm = normalize(text)
    spans: list[tuple[str, int, int]] = []
    start = 0

    def _add(seg_start: int, seg_end: int) -> None:
        raw = norm[seg_start:seg_end]
        lead = len(raw) - len(raw.lstrip())
        s_start = seg_start + lead
        s_text = norm[s_start:seg_end].rstrip()
        if s_text:
            spans.append((s_text, s_start, s_start + len(s_text)))

    for m in _SENTENCE_SPLIT.finditer(norm):
        _add(start, m.start())
        start = m.end()
    _add(start, len(norm))
    return norm, spans


def _score_sentence(sentence: str) -> tuple[float, list[str]]:
    toks = tokenize(sentence)
    reasons: list[str] = []
    if not toks:
        return 0.0, reasons

    score = 0.0
    lowered = sentence.lower()

    if toks[0] in TRANSITION_WORDS:
        score += 0.4
        reasons.append(f'formulaic opener "{toks[0]}"')

    favored = [t for t in toks if t in AI_FAVORED_WORDS]
    if favored:
        score += clamp(0.25 * len(favored))
        reasons.append("AI-favored vocab: " + ", ".join(sorted(set(favored))[:3]))

    matched_phrases = [p for p in TRANSITION_PHRASES if p in lowered]
    if matched_phrases:
        score += clamp(0.2 * len(matched_phrases))
        reasons.append(f'stock phrase "{matched_phrases[0]}"')

    n = len(toks)
    if n >= 30:
        score += 0.2
        reasons.append(f"very long ({n} words)")

    has_human = (
        bool(CONTRACTION.search(sentence))
        or any(t in FIRST_PERSON for t in toks)
        or any(t in HEDGE_WORDS for t in toks)
    )
    if not has_human and n >= 12:
        score += 0.15
        reasons.append("no contractions/first-person/hedging")

    return clamp(score), reasons


def flag_sentences(
    text: str,
    top_n: int = 5,
    min_score: float = 0.4,
) -> list[FlaggedSpan]:
    """Return the most AI-like sentences, highest score first.

    Args:
        text: Document to inspect.
        top_n: Maximum number of spans to return.
        min_score: Only return sentences scoring at or above this (0..1).
    """
    _, spans = _sentence_spans(text)
    flagged: list[FlaggedSpan] = []
    for sent, start, end in spans:
        score, reasons = _score_sentence(sent)
        if score >= min_score:
            flagged.append(
                FlaggedSpan(
                    text=sent, start=start, end=end, score=round(score, 3), reasons=reasons
                )
            )
    flagged.sort(key=lambda s: s.score, reverse=True)
    return flagged[:top_n]


def render_spans_text(spans: list[FlaggedSpan]) -> str:
    if not spans:
        return "Flagged sections: none above threshold."
    lines = ["Flagged sections (most AI-like first):"]
    for s in spans:
        lines.append(
            f"  [{s.score * 100:5.1f}%] (chars {s.start}-{s.end}) {_snippet(s.text)}"
        )
        if s.reasons:
            lines.append(f"           reasons: {'; '.join(s.reasons)}")
    return "\n".join(lines)


def render_spans_markdown(spans: list[FlaggedSpan]) -> str:
    if not spans:
        return "## Flagged sections\n\n_None above threshold._"
    lines = ["## Flagged sections", "", "| Score | Chars | Reasons | Excerpt |", "| ---: | --- | --- | --- |"]
    for s in spans:
        snippet = _snippet(s.text).replace("|", "\\|")
        reasons = "; ".join(s.reasons).replace("|", "\\|") or "—"
        lines.append(f"| {s.score * 100:.1f}% | {s.start}-{s.end} | {reasons} | {snippet} |")
    return "\n".join(lines)


def render_spans_html(spans: list[FlaggedSpan]) -> str:
    if not spans:
        return "<h2>Flagged sections</h2><p>None above threshold.</p>"
    rows = []
    for s in spans:
        rows.append(
            "<tr>"
            f'<td class="num">{s.score * 100:.1f}%</td>'
            f'<td class="num">{s.start}-{s.end}</td>'
            f"<td>{_html.escape('; '.join(s.reasons))}</td>"
            f"<td>{_html.escape(_snippet(s.text, 120))}</td>"
            "</tr>"
        )
    return (
        "<h2>Flagged sections</h2><table>"
        "<thead><tr><th>Score</th><th>Chars</th><th>Reasons</th><th>Excerpt</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table>"
    )
