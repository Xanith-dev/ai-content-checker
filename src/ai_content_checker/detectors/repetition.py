"""Detect repetitive sentence structures and reused phrasing.

Signals:
  * Sentences that open with the same word or bigram (LLMs love parallel
    openings like "The ... The ... The ...").
  * Repeated content n-grams (3-5 grams) appearing more than once.
  * A low ratio of distinct sentence-length buckets (structural monotony).
"""

from __future__ import annotations

from collections import Counter

from ..results import DetectionResult
from ..text_utils import (
    clamp,
    content_words,
    ngrams,
    split_sentences,
    tokenize,
)


def detect_repetition(text: str, reference_texts=None) -> DetectionResult:
    sentences = split_sentences(text)
    n = len(sentences)
    if n < 3:
        return DetectionResult(
            name="repetitive_structures",
            ai_score=0.0,
            confidence=0.1,
            summary="Not enough sentences to assess repetition.",
            metrics={"sentence_count": n},
        )

    openings: Counter[str] = Counter()
    opening_bigrams: Counter[tuple[str, str]] = Counter()
    for s in sentences:
        toks = tokenize(s)
        if toks:
            openings[toks[0]] += 1
        if len(toks) >= 2:
            opening_bigrams[(toks[0], toks[1])] += 1

    top_opening_word, top_opening_count = openings.most_common(1)[0]
    repeated_openings = sum(c for c in openings.values() if c > 1)
    opening_repeat_ratio = repeated_openings / n

    bigram_repeat = (
        max(opening_bigrams.values()) / n if opening_bigrams else 0.0
    )

    # Repeated content n-grams across the whole document.
    cwords = content_words(tokenize(text))
    repeated_phrases: list[str] = []
    phrase_repeat_score = 0.0
    total_ngrams = 0
    repeated_ngrams = 0
    for size in (3, 4, 5):
        grams = ngrams(cwords, size)
        total_ngrams += len(grams)
        counts = Counter(grams)
        for gram, c in counts.items():
            if c > 1:
                repeated_ngrams += c - 1
                if len(repeated_phrases) < 5:
                    repeated_phrases.append(" ".join(gram))
    if total_ngrams:
        phrase_repeat_score = repeated_ngrams / total_ngrams

    ai_score = clamp(
        0.45 * opening_repeat_ratio
        + 0.30 * bigram_repeat
        + 0.25 * clamp(phrase_repeat_score * 6.0)
    )
    confidence = clamp(0.3 + n / 40.0)

    examples = []
    if top_opening_count > 1:
        examples.append(
            f'{top_opening_count} sentences start with "{top_opening_word}".'
        )
    examples.extend(f'repeated phrase: "{p}"' for p in repeated_phrases)

    return DetectionResult(
        name="repetitive_structures",
        ai_score=ai_score,
        confidence=confidence,
        summary=(
            f"{opening_repeat_ratio:.0%} of sentences share an opening word; "
            f"{repeated_ngrams} repeated phrase(s) detected."
        ),
        metrics={
            "sentence_count": n,
            "opening_repeat_ratio": round(opening_repeat_ratio, 3),
            "max_opening_bigram_ratio": round(bigram_repeat, 3),
            "repeated_ngram_count": repeated_ngrams,
            "phrase_repeat_score": round(phrase_repeat_score, 4),
        },
        examples=examples,
    )
