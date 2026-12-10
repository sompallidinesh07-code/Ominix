"""Pull durable facts out of what the user types.

The captures used to be greedy and unbounded: ``my name is (.+)`` applied to
"my name is Ravi and I want to become a data scientist" stored the name as
*"Ravi and I want to become a data scientist"*, and that string then went into
every subsequent prompt as fact. Two things keep it honest now — captures stop
at the first clause boundary, and each field has a word budget, because a name
is not eight words long.

``lower_text`` was computed and never used; matching happens against the
original string with ``re.IGNORECASE`` so the stored value keeps its
capitalisation.
"""

from __future__ import annotations

import re

# Everything up to the first clause boundary. Deliberately excludes commas and
# full stops: cutting a value short is recoverable, swallowing a paragraph is
# not.
CLAUSE = r"[^,.;:!?\n]+"

# A capture that runs into one of these has left the fact behind.
CONNECTIVES = {
    "and", "but", "so", "because", "since", "while", "although", "though",
    "however", "then", "also", "plus", "who", "which", "that", "when", "if",
    "as", "for", "with",
}

# Words that are never the whole answer.
FILLER = {"a", "an", "the", "my", "is", "am", "i"}

VALUE_LIMIT = 80

# (key, pattern, word budget). Order matters: the first match for a key wins,
# so put the more specific phrasing first.
PATTERNS: list[tuple[str, str, int]] = [
    ("name", rf"\bmy name(?:'s| is)\s+({CLAUSE})", 3),
    ("name", rf"\b(?:i am|i'm)\s+called\s+({CLAUSE})", 3),
    ("college", rf"\bi\s+study\s+at\s+({CLAUSE})", 6),
    ("college", rf"\bi(?:'m| am)\s+studying\s+at\s+({CLAUSE})", 6),
    ("education", rf"\bi(?:'m| am)\s+an?\s+({CLAUSE}?\s*student)", 5),
    ("goal", rf"\bi\s+want\s+to\s+(?:become|be)\s+an?\s+({CLAUSE})", 6),
    ("goal", rf"\bmy\s+goal\s+is\s+to\s+({CLAUSE})", 8),
    ("role", rf"\bi\s+work\s+as\s+an?\s+({CLAUSE})", 6),
    ("location", rf"\bi\s+live\s+in\s+({CLAUSE})", 4),
    (
        "language",
        r"\bi\s+prefer\s+(python|java|c\+\+|c#|javascript|typescript|go|rust|"
        r"sql|kotlin|swift|ruby|php)\b",
        1,
    ),
    (
        "language",
        r"\bmy\s+favou?rite\s+language\s+is\s+(python|java|c\+\+|c#|javascript|"
        r"typescript|go|rust|sql|kotlin|swift|ruby|php)\b",
        1,
    ),
]

_COMPILED = [
    (key, re.compile(pattern, re.IGNORECASE), budget)
    for key, pattern, budget in PATTERNS
]


def _tidy(value: str, budget: int) -> str:
    """Cut a capture down to the part that is actually the fact."""
    words = value.strip().split()
    kept: list[str] = []

    for word in words:
        if len(kept) >= budget:
            break
        # A connective marks the end of this clause's subject.
        if word.lower().strip(".,;:!?") in CONNECTIVES:
            break
        kept.append(word)

    result = " ".join(kept).strip(" -–—'\"")
    if len(result) > VALUE_LIMIT:
        result = result[:VALUE_LIMIT].rsplit(" ", 1)[0]

    # "the" or "a" alone is not worth remembering.
    if result.lower() in FILLER:
        return ""
    return result


def extract_memory(text) -> dict[str, str]:
    """Return the facts found in ``text``, keyed by what they describe."""
    if not text or not str(text).strip():
        return {}

    text = str(text)
    memories: dict[str, str] = {}

    for key, pattern, budget in _COMPILED:
        if key in memories:
            continue

        match = pattern.search(text)
        if not match:
            continue

        value = _tidy(match.group(1), budget)
        if value:
            memories[key] = value

    return memories
