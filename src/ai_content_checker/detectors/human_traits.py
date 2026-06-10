"""Verify presence of natural "human" writing markers.

The fewer human markers a text has, the more AI-like we judge it. Markers:
  * contractions ("don't", "it's")
  * hedging / informal words ("maybe", "honestly", "kinda")
  * first-person voice
  * parentheticals and em/en dashes used as asides
  * exclamations / questions (emotional variation)
  * mild "imperfections" (sentence fragments, very short asides)

This detector returns ``ai_score = 1 - human_signal``.
"""

from __future__ import annotations

import re

from ..results import DetectionResult
from ..text_utils import (
    CONTRACTION,
    FIRST_PERSON,
    HEDGE_WORDS,
    clamp,
    split_sentences,
    tokenize,
)

_DASH = re.compile(r"[—–]|(?:\s-\s)")
_PAREN = re.compile(r"\([^)]{1,80}\)")


def verify_human_traits(text: str, reference_texts=None) -> DetectionResult:
    tokens = tokenize(text)
    total = len(tokens)
    sentences = split_sentences(text)
    if total < 30 or len(sentences) < 3:
        return DetectionResult(
            name="human_patterns",
            ai_score=0.0,
            confidence=0.1,
            summary="Too little text to assess human traits.",
            metrics={"token_count": total},
        )

    contractions = len(CONTRACTION.findall(text))
    hedges = sum(1 for t in tokens if t in HEDGE_WORDS)
    first_person = sum(1 for t in tokens if t in FIRST_PERSON)
    dashes = len(_DASH.findall(text))
    parens = len(_PAREN.findall(text))
    exclamations = text.count("!")
    questions = text.count("?")
    short_sentences = sum(1 for s in sentences if 1 <= len(tokenize(s)) <= 4)

    per_1k = lambda x: (x / total) * 1000  # noqa: E731

    # Build a human signal in 0..1 from densities (each capped).
    signal = (
        clamp(per_1k(contractions) / 15.0) * 0.25
        + clamp(per_1k(hedges) / 8.0) * 0.20
        + clamp(per_1k(first_person) / 20.0) * 0.15
        + clamp(per_1k(dashes + parens) / 6.0) * 0.15
        + clamp((exclamations + questions) / max(len(sentences), 1) / 0.15) * 0.10
        + clamp(short_sentences / max(len(sentences), 1) / 0.15) * 0.15
    )
    human_signal = clamp(signal)
    ai_score = clamp(1.0 - human_signal)
    confidence = clamp(0.25 + total / 700.0)

    examples = []
    if contractions:
        examples.append(f"contractions: {contractions}")
    if hedges:
        examples.append(f"hedging words: {hedges}")
    if first_person:
        examples.append(f"first-person pronouns: {first_person}")
    if not examples:
        examples.append("no contractions, hedging, or first-person voice found")

    return DetectionResult(
        name="human_patterns",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"Human-marker signal {human_signal:.0%} "
            f"({'sparse -> AI-like' if human_signal < 0.4 else 'present'})."
        ),
        metrics={
            "token_count": total,
            "contractions": contractions,
            "hedge_words": hedges,
            "first_person": first_person,
            "dashes_parentheticals": dashes + parens,
            "human_signal": round(human_signal, 3),
        },
        examples=examples,
    )
