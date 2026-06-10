"""Lightweight, dependency-free text processing helpers.

Everything here is pure Python/stdlib so the package stays easy to install and
fast to test. The helpers are intentionally simple heuristics rather than full
NLP models; the detectors layered on top document their own limitations.
"""

from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache

# A sentence terminator followed by whitespace and a capital/quote/paren.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]?\s+(?=[\"'(\[A-Z0-9])")
_WORD = re.compile(r"[A-Za-z']+")
_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n+")

# Function/stop words used for stylometric "skeletons" and similarity.
STOP_WORDS = frozenset(
    """
    a an the and or but if while of to in on at by for with about against between into
    through during before after above below from up down out off over under again further
    then once here there when where why how all any both each few more most other some such
    no nor not only own same so than too very can will just is am are was were be been being
    do does did have has had this that these those i you he she it we they me him her us them
    my your his its our their as
    """.split()
)

# Words/phrases empirically over-represented in LLM prose. Used only as a
# weak signal; presence alone never proves AI authorship.
AI_FAVORED_WORDS = frozenset(
    """
    delve delved delving tapestry realm realms underscore underscores underscoring
    leverage leveraging leveraged navigate navigating navigated landscape multifaceted
    pivotal crucial nuanced nuance robust seamless seamlessly holistic holistically
    intricate intricacies myriad plethora paramount foster fostering cultivate
    cultivating embark embarking testament harness harnessing elevate elevating
    bolster bolstering streamline streamlined unlock unlocking unleash empower
    empowering vibrant bustling meticulous meticulously commendable noteworthy
    realmofpossibility
    """.split()
)

# Formulaic transitions LLMs tend to start sentences with.
TRANSITION_WORDS = frozenset(
    """
    however moreover furthermore additionally consequently therefore thus hence
    nevertheless nonetheless meanwhile subsequently accordingly notably importantly
    overall ultimately firstly secondly thirdly finally indeed similarly likewise
    conversely
    """.split()
)
TRANSITION_PHRASES = (
    "in conclusion",
    "in summary",
    "on the other hand",
    "in addition",
    "as a result",
    "in other words",
    "for instance",
    "for example",
    "in today's world",
    "in the realm of",
    "it is important to note",
    "it is worth noting",
    "when it comes to",
    "at the end of the day",
)

# Markers of natural human writing.
HEDGE_WORDS = frozenset(
    """
    maybe perhaps probably guess think feel kinda sorta somewhat honestly basically
    actually literally really pretty quite reckon suppose seems
    """.split()
)
CONTRACTION = re.compile(r"\b\w+'(?:t|s|re|ve|ll|d|m)\b", re.IGNORECASE)
FIRST_PERSON = frozenset("i me my mine myself we us our ours".split())


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def split_paragraphs(text: str) -> list[str]:
    parts = [p.strip() for p in _PARAGRAPH_SPLIT.split(normalize(text))]
    return [p for p in parts if p]


def split_sentences(text: str) -> list[str]:
    text = normalize(text).strip()
    if not text:
        return []
    # Flatten single newlines so wrapped lines do not look like sentence breaks.
    flattened = re.sub(r"(?<![.!?])\n(?!\s*\n)", " ", text)
    pieces = _SENTENCE_SPLIT.split(flattened)
    sentences: list[str] = []
    for piece in pieces:
        piece = piece.strip()
        if piece:
            sentences.extend(s.strip() for s in piece.split("\n") if s.strip())
    return sentences


def tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in _WORD.finditer(text)]


def content_words(tokens: list[str]) -> list[str]:
    return [t for t in tokens if t not in STOP_WORDS and len(t) > 2]


def ngrams(items: list[str], n: int) -> list[tuple[str, ...]]:
    if n <= 0 or len(items) < n:
        return []
    return [tuple(items[i : i + n]) for i in range(len(items) - n + 1)]


@lru_cache(maxsize=4096)
def count_syllables(word: str) -> int:
    word = word.lower().strip("'")
    if not word:
        return 0
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_vowel = ch in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    # Silent trailing "e" (but keep the syllable in "-le" words like "table").
    if word.endswith("e") and not word.endswith("le") and count > 1:
        count -= 1
    return max(count, 1)


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def stdev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return var**0.5


def coefficient_of_variation(values: list[float]) -> float:
    m = mean(values)
    if m == 0:
        return 0.0
    return stdev(values) / m


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def function_word_profile(tokens: list[str]) -> Counter:
    return Counter(t for t in tokens if t in STOP_WORDS)
