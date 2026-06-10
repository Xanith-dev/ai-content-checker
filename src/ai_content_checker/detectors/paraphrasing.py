"""Paraphrasing / cross-document reuse and "humanized AI" detection.

When ``reference_texts`` are supplied we measure:
  * Exact phrase reuse: shared 4-grams between the text and references.
  * Lexical overlap: Jaccard similarity of content-word sets.

With or without references we also estimate "humanized AI" -- formal,
high-register prose that has had a few informal markers or typos sprinkled in
to evade detectors. That mix (formal backbone + scattered informality) is
itself suspicious.
"""

from __future__ import annotations

import re

from ..results import DetectionResult
from ..text_utils import (
    AI_FAVORED_WORDS,
    CONTRACTION,
    HEDGE_WORDS,
    clamp,
    content_words,
    jaccard,
    mean,
    ngrams,
    split_sentences,
    tokenize,
)

_LONG_WORD = re.compile(r"[A-Za-z]{10,}")


def _reuse_against_refs(text: str, refs: list[str]):
    text_grams = set(ngrams(content_words(tokenize(text)), 4))
    if not text_grams:
        return 0.0, 0.0, []
    best_jaccard = 0.0
    shared_examples: list[str] = []
    text_words = set(content_words(tokenize(text)))
    total_shared = 0
    for ref in refs:
        ref_grams = set(ngrams(content_words(tokenize(ref)), 4))
        shared = text_grams & ref_grams
        total_shared += len(shared)
        for g in list(shared)[:3]:
            if len(shared_examples) < 5:
                shared_examples.append(" ".join(g))
        ref_words = set(content_words(tokenize(ref)))
        best_jaccard = max(best_jaccard, jaccard(text_words, ref_words))
    reuse_ratio = total_shared / max(len(text_grams), 1)
    return reuse_ratio, best_jaccard, shared_examples


def analyze_paraphrasing(text: str, reference_texts=None) -> DetectionResult:
    refs = [r for r in (reference_texts or []) if r and r.strip()]
    tokens = tokenize(text)
    total = len(tokens)
    if total < 30:
        return DetectionResult(
            name="paraphrasing",
            ai_score=0.0,
            confidence=0.1,
            summary="Too little text to assess paraphrasing.",
            metrics={"token_count": total},
        )

    reuse_ratio = 0.0
    best_jaccard = 0.0
    shared_examples: list[str] = []
    if refs:
        reuse_ratio, best_jaccard, shared_examples = _reuse_against_refs(text, refs)

    # "Humanized AI": formal backbone (AI-favored vocab + long words) combined
    # with a thin layer of informality (a few contractions/hedges).
    favored = sum(1 for t in tokens if t in AI_FAVORED_WORDS)
    long_words = len(_LONG_WORD.findall(text))
    formality = clamp((favored / total) * 200 + (long_words / total) * 8)
    informal = CONTRACTION.findall(text)
    hedges = sum(1 for t in tokens if t in HEDGE_WORDS)
    informal_density = (len(informal) + hedges) / total
    # Suspicious when formality is high but only a *sprinkle* of informality.
    sprinkle = 1.0 if 0 < informal_density < 0.01 else clamp(1.0 - informal_density * 60)
    humanized_score = clamp(formality * sprinkle)

    if refs:
        ai_score = clamp(0.55 * clamp(reuse_ratio * 4) + 0.25 * best_jaccard + 0.20 * humanized_score)
        confidence = clamp(0.4 + min(len(refs), 5) / 8.0)
        summary = (
            f"{reuse_ratio:.0%} of 4-grams reused vs references; "
            f"max lexical overlap {best_jaccard:.0%}."
        )
    else:
        ai_score = humanized_score
        confidence = 0.3
        summary = (
            "No reference texts supplied; reporting 'humanized AI' estimate only."
        )

    examples = [f'shared phrase: "{p}"' for p in shared_examples]
    if humanized_score > 0.4:
        examples.append("formal register with only sparse informal markers")

    return DetectionResult(
        name="paraphrasing",
        ai_score=ai_score,
        confidence=confidence,
        summary=summary,
        metrics={
            "reference_count": len(refs),
            "ngram_reuse_ratio": round(reuse_ratio, 3),
            "max_lexical_overlap": round(best_jaccard, 3),
            "humanized_ai_score": round(humanized_score, 3),
            "avg_sentence_words": round(
                mean([float(len(tokenize(s))) for s in split_sentences(text)]) or 0.0, 2
            ),
        },
        examples=examples,
    )
