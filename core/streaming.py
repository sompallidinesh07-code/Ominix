"""Progressive rendering of a finished answer.

The provider returns a complete string, so this is presentation only.

Two changes from the previous version. The "Animate replies" setting is now
actually read — it was saved, documented as honoured, and never consulted, so
the toggle did nothing. And the reveal is spread over a fixed time budget: the
old implementation slept 8 ms per character, which turned a 3,000 character
answer into a 24 second freeze *after* the model had already replied. Long
answers are not animated at all, where the delay would be invisible anyway.
"""

from __future__ import annotations

import re
import time

import streamlit as st

from ui.chat_ui import message_actions

# Past this length the animation only delays the answer.
ANIMATION_CHAR_LIMIT = 4000
ANIMATION_SECONDS = 1.2


def _reveal(text: str):
    """Yield word-sized pieces, spreading the budget over the whole answer."""
    tokens = re.findall(r"\S+\s*", text)
    if not tokens:
        yield text
        return

    delay = ANIMATION_SECONDS / len(tokens)
    for index, token in enumerate(tokens):
        yield token
        # No point sleeping if the remaining tokens arrive faster than a frame.
        if delay > 0.005 and index < len(tokens) - 1:
            time.sleep(delay)


def stream_response(answer: str, index: int | str = "live") -> str:
    """Render ``answer`` as an assistant turn and return the text."""
    if not answer:
        return ""

    # Imported here rather than at module scope: settings_page pulls in the
    # chat layer, and this module is imported by the chat layer.
    from ui.settings_page import setting

    animate = (
        bool(setting("set_streaming"))
        and len(answer) <= ANIMATION_CHAR_LIMIT
    )

    with st.container(
        horizontal=True,
        horizontal_alignment="left",
        key=f"omnix-assistant-message-{index}",
    ):
        st.markdown(":material/auto_awesome:")
        with st.container():
            if animate:
                st.write_stream(_reveal(answer))
            else:
                st.markdown(answer)
        message_actions(answer, index, show_regenerate=False)

    return answer
