"""Contextual / author-consistency analysis.

This detector is deliberately conservative and reports low confidence, because
true contextual checks (does this match the author? are these facts real?)
require external knowledge this library does not have.

What it actually does:
  * Stylometric distance from ``reference_texts`` (treated as the author's
    historical writing): compares average sentence length and function-word
    profile. A large deviation suggests the text was not written by the same
    person/process.
  * Heuristic "unsupported specifics" flag: very precise statistics or
    citation-shaped strings with no surrounding hedging are *candidates* for
    fabricated facts -- surfaced for human review, never asserted as false.
"""

from __future__ import annotations

import re

from ..results import DetectionResult
from ..text_utils import (
    clamp,
    function_word_profile,
    jaccard,
    mean,
    split_sentences,
    tokenize,
)

_STAT = re.compile(r"\b\d+(?:\.\d+)?\s?%|\b\d{1,3}(?:,\d{3})+\b|\b\d+\.\d+\b")
_CITATION = re.compile(r"\(([A-Z][a-z]+(?:\s(?:et al\.|and\s[A-Z][a-z]+))?),?\s\d{4}\)")


def _avg_sentence_len(text: str) -> float:
    sents = split_sentences(text)
    if not sents:
        return 0.0
    return mean([float(len(tokenize(s))) for s in sents])


def analyze_context(text: str, reference_texts=None) -> DetectionResult:
    refs = [r for r in (reference_texts or []) if r and r.strip()]
    tokens = tokenize(text)
    total = len(tokens)
    if total < 30:
        return DetectionResult(
            name="contextual_consistency",
            ai_score=0.0,
            confidence=0.1,
            summary="Too little text for contextual analysis.",
            metrics={"token_count": total},
        )

    style_distance = 0.0
    if refs:
        text_len = _avg_sentence_len(text)
        ref_text = "\n\n".join(refs)
        ref_len = _avg_sentence_len(ref_text)
        len_gap = abs(text_len - ref_len) / max(ref_len, 1.0)

        text_profile = set(function_word_profile(tokens))
        ref_profile = set(function_word_profile(tokenize(ref_text)))
        profile_overlap = jaccard(text_profile, ref_profile)
        style_distance = clamp(0.6 * clamp(len_gap) + 0.4 * (1.0 - profile_overlap))

    stats = _STAT.findall(text)
    citations = _CITATION.findall(text)
    specifics_density = (len(stats) + len(citations)) / max(len(split_sentences(text)), 1)
    unsupported_flag = clamp(specifics_density / 0.5)

    if refs:
        ai_score = clamp(0.75 * style_distance + 0.25 * unsupported_flag)
        confidence = clamp(0.35 + min(len(refs), 5) / 10.0)
        summary = (
            f"Stylometric distance from author samples: {style_distance:.0%}."
        )
    else:
        ai_score = clamp(0.4 * unsupported_flag)
        confidence = 0.2
        summary = (
            "No author samples; only flagging unsupported specifics for review."
        )

    examples = []
    if stats:
        examples.append(f"precise statistics to verify: {stats[:5]}")
    if citations:
        examples.append(f"citation-shaped strings to verify: {citations[:5]}")
    if not examples:
        examples.append("no obviously unsupported specifics found")

    return DetectionResult(
        name="contextual_consistency",
        ai_score=ai_score,
        confidence=confidence,
        summary=summary,
        metrics={
            "reference_count": len(refs),
            "style_distance": round(style_distance, 3),
            "statistic_count": len(stats),
            "citation_count": len(citations),
            "unsupported_specifics_flag": round(unsupported_flag, 3),
        },
        examples=examples,
    )
