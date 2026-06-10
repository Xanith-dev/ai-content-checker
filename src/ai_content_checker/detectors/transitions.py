"""Detect formulaic / overused transitions between ideas.

LLMs disproportionately begin sentences with connectors ("Moreover,",
"Furthermore,", "In conclusion,"). Heavy reliance on these is a signal.
"""

from __future__ import annotations

from collections import Counter

from ..results import DetectionResult
from ..text_utils import (
    TRANSITION_PHRASES,
    TRANSITION_WORDS,
    clamp,
    split_sentences,
    tokenize,
)


def check_transitions(text: str, reference_texts=None) -> DetectionResult:
    sentences = split_sentences(text)
    n = len(sentences)
    if n < 3:
        return DetectionResult(
            name="transition_analysis",
            ai_score=0.0,
            confidence=0.1,
            summary="Not enough sentences to assess transitions.",
            metrics={"sentence_count": n},
        )

    lead_hits: Counter[str] = Counter()
    sentences_with_lead = 0
    for s in sentences:
        toks = tokenize(s)
        if toks and toks[0] in TRANSITION_WORDS:
            lead_hits[toks[0]] += 1
            sentences_with_lead += 1

    lowered = text.lower()
    phrase_hits: Counter[str] = Counter()
    for phrase in TRANSITION_PHRASES:
        c = lowered.count(phrase)
        if c:
            phrase_hits[phrase] += c

    lead_ratio = sentences_with_lead / n
    phrase_density = sum(phrase_hits.values()) / n

    ai_score = clamp(0.7 * clamp(lead_ratio / 0.35) + 0.3 * clamp(phrase_density / 0.5))
    confidence = clamp(0.3 + n / 35.0)

    examples = [f'lead "{w}" x{c}' for w, c in lead_hits.most_common(4)]
    examples.extend(f'phrase "{p}" x{c}' for p, c in phrase_hits.most_common(3))

    return DetectionResult(
        name="transition_analysis",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"{lead_ratio:.0%} of sentences open with a formulaic connector."
        ),
        metrics={
            "sentence_count": n,
            "lead_transition_ratio": round(lead_ratio, 3),
            "transition_phrase_count": sum(phrase_hits.values()),
        },
        examples=examples,
    )
