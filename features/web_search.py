"""DuckDuckGo web search.

Two things differ from the previous version. Results are cached for ten
minutes, because the search workspace re-runs this function on every keystroke
and DuckDuckGo rate-limits aggressively — uncached, a few seconds of typing was
enough to get the session throttled. And the import is lazy, so a missing
``duckduckgo-search`` package degrades to a readable message instead of taking
down the app at startup.
"""

from __future__ import annotations

import streamlit as st

MAX_RESULTS = 6
CACHE_TTL = 600  # seconds


def _ddgs_text(query: str, max_results: int) -> list[dict]:
    """Call DuckDuckGo, tolerating the two argument styles in the wild."""
    from duckduckgo_search import DDGS

    with DDGS() as ddgs:
        try:
            return list(ddgs.text(query, max_results=max_results))
        except TypeError:
            # Some releases made the query keyword-only.
            return list(ddgs.text(keywords=query, max_results=max_results))


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def _search(query: str, max_results: int) -> tuple[list[dict], str]:
    """Return ``(results, error)``.

    Both halves are cached together on purpose. A cached function must be
    pure — writing the error into session_state from in here would leave a
    stale message on screen every time the cache was hit.
    """
    query = (query or "").strip()
    if not query:
        return [], ""

    try:
        raw = _ddgs_text(query, max_results)
    except ImportError:
        return [], (
            "Web search needs the duckduckgo-search package. "
            "Run: pip install duckduckgo-search"
        )
    except Exception as exc:
        return [], f"Search failed: {exc}"

    return [
        {
            "title": item.get("title") or "Untitled",
            "body": item.get("body") or "",
            "href": item.get("href") or item.get("url") or "",
        }
        for item in raw
    ], ""


def search_results(query: str, max_results: int = MAX_RESULTS) -> list[dict]:
    """Normalised results: ``title``, ``body``, ``href``. Never raises.

    An empty list means "nothing to show"; ``search_error`` explains why.
    """
    results, error = _search(query, max_results)
    st.session_state["_search_error"] = error
    return results


def search_error() -> str:
    """Reason the last search returned nothing, or an empty string."""
    return st.session_state.get("_search_error", "")


def search_web(query: str) -> str:
    """Flatten results into context text for the model."""
    results = search_results(query)
    if not results:
        return search_error() or "No search results found."

    return "\n\n".join(
        f"Title: {r['title']}\nURL: {r['href']}\nBody: {r['body']}"
        for r in results
    )


def build_web_query(prompt: str) -> str:
    """Wrap the user's question with fresh web context."""
    return f"""Web context:

{search_web(prompt)}

Question:

{prompt}

Answer using the web information above. Cite the source URLs you relied on,
and say so plainly if the context does not cover the question.
"""
