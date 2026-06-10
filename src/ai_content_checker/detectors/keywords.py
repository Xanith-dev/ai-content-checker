"""Flag overuse of AI-favored vocabulary and over-repeated content words."""

from __future__ import annotations

from collections import Counter

from ..results import DetectionResult
from ..text_utils import (
    AI_FAVORED_WORDS,
    clamp,
    content_words,
    tokenize,
)


def check_keyword_usage(text: str, reference_texts=None) -> DetectionResult:
    tokens = tokenize(text)
    total = len(tokens)
    if total < 30:
        return DetectionResult(
            name="keyword_frequency",
            ai_score=0.0,
            confidence=0.1,
            summary="Too little text to assess keyword usage.",
            metrics={"token_count": total},
        )

    favored_hits = [t for t in tokens if t in AI_FAVORED_WORDS]
    favored_counts = Counter(favored_hits)
    favored_rate = len(favored_hits) / total
    # Density per 1000 words is easier to reason about.
    favored_per_1k = favored_rate * 1000

    # Over-repetition of any single content word.
    cwords = content_words(tokens)
    content_counts = Counter(cwords)
    top_word, top_count = ("", 0)
    if content_counts:
        top_word, top_count = content_counts.most_common(1)[0]
    top_content_rate = top_count / total if total else 0.0

    # Scoring: favored vocab is the stronger signal.
    favored_score = clamp(favored_per_1k / 12.0)  # ~12 per 1k saturates
    overrep_score = clamp((top_content_rate - 0.02) / 0.05)
    ai_score = clamp(0.7 * favored_score + 0.3 * overrep_score)
    confidence = clamp(0.3 + total / 800.0)

    examples = [f'"{w}" x{c}' for w, c in favored_counts.most_common(5)]
    if top_count > 2:
        examples.append(f'most frequent content word: "{top_word}" x{top_count}')

    return DetectionResult(
        name="keyword_frequency",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"{len(favored_hits)} AI-favored term(s) "
            f"({favored_per_1k:.1f} per 1k words)."
        ),
        metrics={
            "token_count": total,
            "favored_word_count": len(favored_hits),
            "favored_per_1k": round(favored_per_1k, 2),
            "top_content_word": top_word,
            "top_content_count": top_count,
        },
        examples=examples,
    )
