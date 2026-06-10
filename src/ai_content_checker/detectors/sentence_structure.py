"""Analyze sentence-length burstiness and complexity uniformity.

Human writing tends to be "bursty": a mix of long and short sentences. LLM
output is often more uniform. We treat *low* variation as more AI-like.

Metrics:
  * Coefficient of variation (CV) of sentence lengths (in words).
  * CV of per-sentence syllables-per-word (complexity uniformity).
  * Burstiness measure derived from CV.
"""

from __future__ import annotations

from ..results import DetectionResult
from ..text_utils import (
    clamp,
    coefficient_of_variation,
    count_syllables,
    mean,
    split_sentences,
    tokenize,
)


def analyze_sentence_structure(text: str, reference_texts=None) -> DetectionResult:
    sentences = split_sentences(text)
    n = len(sentences)
    if n < 4:
        return DetectionResult(
            name="sentence_complexity",
            ai_score=0.0,
            confidence=0.1,
            summary="Not enough sentences to assess burstiness.",
            metrics={"sentence_count": n},
        )

    lengths: list[float] = []
    complexities: list[float] = []
    for s in sentences:
        toks = tokenize(s)
        if not toks:
            continue
        lengths.append(float(len(toks)))
        syl = sum(count_syllables(t) for t in toks)
        complexities.append(syl / len(toks))

    length_cv = coefficient_of_variation(lengths)
    complexity_cv = coefficient_of_variation(complexities)

    # Map CV to an AI score. Human prose commonly has length CV ~0.5-0.8.
    # Very low CV (uniform) -> AI-like. We invert and scale.
    length_uniformity = clamp(1.0 - length_cv / 0.6)
    complexity_uniformity = clamp(1.0 - complexity_cv / 0.25)

    ai_score = clamp(0.7 * length_uniformity + 0.3 * complexity_uniformity)
    confidence = clamp(0.3 + n / 35.0)

    return DetectionResult(
        name="sentence_complexity",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"Sentence-length variation (CV={length_cv:.2f}); "
            f"{'low burstiness (AI-like)' if length_uniformity > 0.5 else 'natural burstiness'}."
        ),
        metrics={
            "sentence_count": n,
            "mean_length": round(mean(lengths), 2),
            "length_cv": round(length_cv, 3),
            "complexity_cv": round(complexity_cv, 3),
            "length_uniformity": round(length_uniformity, 3),
        },
        examples=[
            f"shortest sentence: {int(min(lengths))} words",
            f"longest sentence: {int(max(lengths))} words",
        ],
    )
