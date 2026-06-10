"""Document-level structural uniformity analysis.

LLM output often has suspiciously even structure: paragraphs of near-equal
length, evenly sized sections, and little variation in how blocks are built.

Signals:
  * Low coefficient of variation of paragraph lengths (in words).
  * Uniform sentences-per-paragraph counts.
  * Highly regular section sizing when headings/list markers are present.
"""

from __future__ import annotations

import re

from ..results import DetectionResult
from ..text_utils import (
    clamp,
    coefficient_of_variation,
    mean,
    split_paragraphs,
    split_sentences,
    tokenize,
)

_HEADING = re.compile(r"^(#{1,6}\s|\d+[.)]\s|[-*]\s)", re.MULTILINE)


def analyze_structure(text: str, reference_texts=None) -> DetectionResult:
    paragraphs = split_paragraphs(text)
    if len(paragraphs) < 3:
        return DetectionResult(
            name="structural_uniformity",
            ai_score=0.0,
            confidence=0.15,
            summary="Fewer than 3 paragraphs; structural signal is weak.",
            metrics={"paragraph_count": len(paragraphs)},
        )

    para_word_lengths = [float(len(tokenize(p))) for p in paragraphs]
    para_sentence_counts = [float(len(split_sentences(p))) for p in paragraphs]

    length_cv = coefficient_of_variation(para_word_lengths)
    sentence_cv = coefficient_of_variation(para_sentence_counts)

    length_uniformity = clamp(1.0 - length_cv / 0.5)
    sentence_uniformity = clamp(1.0 - sentence_cv / 0.6)

    marker_count = len(_HEADING.findall(text))

    ai_score = clamp(0.6 * length_uniformity + 0.4 * sentence_uniformity)
    confidence = clamp(0.25 + len(paragraphs) / 18.0)

    return DetectionResult(
        name="structural_uniformity",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"{len(paragraphs)} paragraphs; length CV={length_cv:.2f} "
            f"({'very uniform (AI-like)' if length_uniformity > 0.5 else 'varied'})."
        ),
        metrics={
            "paragraph_count": len(paragraphs),
            "mean_paragraph_words": round(mean(para_word_lengths), 2),
            "paragraph_length_cv": round(length_cv, 3),
            "paragraph_sentence_cv": round(sentence_cv, 3),
            "section_marker_count": marker_count,
        },
        examples=[
            f"paragraph word counts: {[int(x) for x in para_word_lengths]}",
        ],
    )
