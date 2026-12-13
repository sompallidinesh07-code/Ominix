"""Decide what a prompt is asking for: chat, a document, an image, or the web.

The previous version matched bare substrings against a list that included
"today", "current", "price", "result", and "score". Because the test was
``word in prompt``, a question like "how do I get the current value of a
variable" was routed to a web search, and so was "explain the result of a join"
— "result" is a substring of nothing unusual, it's just an ordinary English
word. Worse, substring matching meant "gold" matched "goldberg" and "ipl"
matched "multiple" and "discipline".

Two changes fix that. Matching is now on word boundaries, and the vague single
words are only honoured as part of a phrase that actually implies live data
("current price", not "current"). An explicit "search the web for…" always
wins, and a prompt that opens with an authoring verb never goes to search —
"write a function that prints today's date" is a coding question that happens
to contain the word today.
"""

from __future__ import annotations

import re

# An explicit instruction to go and look something up. Always honoured.
SEARCH_REQUESTS = (
    "search the web",
    "search online",
    "search for",
    "web search",
    "google it",
    "google for",
    "look it up",
    "look this up",
    "on the internet",
    "browse the web",
)

# Words that, on their own, mean the answer changes from day to day.
LIVE_WORDS = (
    "today",
    "tonight",
    "yesterday",
    "latest",
    "news",
    "headlines",
    "weather",
    "forecast",
    "trending",
)

# Vague on their own, unambiguous in company.
LIVE_PHRASES = (
    "right now",
    "as of now",
    "up to date",
    "this week",
    "this month",
    "current price",
    "current rate",
    "current score",
    "current value of gold",
    "currently trading",
    "stock price",
    "share price",
    "gold price",
    "gold rate",
    "silver price",
    "exchange rate",
    "live score",
    "final score",
    "match score",
    "who won",
    "who is winning",
    "release date",
    "just announced",
    "recently released",
    "recent news",
)

# A prompt that opens this way is asking for work on text or code, even if it
# mentions a date or a price further along.
AUTHORING_OPENERS = (
    "write",
    "rewrite",
    "code",
    "implement",
    "refactor",
    "debug",
    "fix",
    "optimise",
    "optimize",
    "convert",
    "translate",
)


def _boundary_pattern(terms: tuple[str, ...]) -> re.Pattern:
    """Match any of ``terms`` as whole words rather than as substrings."""
    joined = "|".join(re.escape(term) for term in terms)
    return re.compile(rf"\b(?:{joined})\b")


_SEARCH_RE = _boundary_pattern(SEARCH_REQUESTS)
_LIVE_RE = _boundary_pattern(LIVE_WORDS + LIVE_PHRASES)
_AUTHORING_RE = _boundary_pattern(AUTHORING_OPENERS)
_SPACES_RE = re.compile(r"\s+")


def detect_task(prompt, has_pdf: bool = False, has_image: bool = False) -> str:
    """Return one of ``"vision"``, ``"pdf"``, ``"web"``, or ``"chat"``.

    An attachment settles it: a question asked with an image or a PDF in hand
    is almost always about that file. Otherwise the wording decides.
    """
    if has_image:
        return "vision"

    # Collapse runs of whitespace so "right   now" still reads as a phrase.
    text = _SPACES_RE.sub(" ", (prompt or "").strip().lower())
    if not text:
        return "chat"

    if has_pdf:
        return "pdf"

    if _SEARCH_RE.search(text):
        return "web"

    first_word = text.split(" ", 1)[0].strip(".,:;!?")
    if _AUTHORING_RE.fullmatch(first_word):
        return "chat"

    if _LIVE_RE.search(text):
        return "web"

    return "chat"
