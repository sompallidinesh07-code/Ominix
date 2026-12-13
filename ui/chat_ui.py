"""Rendering for the conversation view.

The important change from the previous version: assistant text goes through
``st.markdown`` directly instead of being wrapped in a raw ``<div>``. Streamlit
does not parse markdown inside raw HTML, so the old wrapper meant every code
block, list and bold span arrived as literal asterisks and backticks.

Layout comes from ``st.container`` alignment rather than CSS overrides of
Streamlit's internal test IDs, which change between releases.
"""

from __future__ import annotations

import streamlit as st

from ui import ui

# Kept short on purpose. A wall of suggestions reads as noise; six give the
# user a sense of range without asking them to choose from a menu.
SUGGESTIONS = [
    "Explain a tricky bit of code",
    "Summarise a PDF I upload",
    "Review my project structure",
    "Write a SQL query",
    "Search the web for me",
    "Draft an email",
]

_ATTACHMENT_ICONS = {
    "pdf": ("description", "violet"),
    "image": ("image", "blue"),
    "code": ("code", "green"),
    "text": ("article", "gray"),
    "project": ("folder_zip", "orange"),
}


# ─────────────────────────────────────────────────────────────
#  Message parts
# ─────────────────────────────────────────────────────────────

def render_user_message(content: str, index: int | str = "live") -> None:
    """Render the user's message on the right without an extra bubble."""
    with st.container(horizontal=True, horizontal_alignment="right"):
        with st.container(key=f"omnix-user-message-{index}"):
            st.markdown(content)


def render_assistant_message(
    content: str,
    index: int | str = "live",
    show_regenerate: bool = False,
) -> None:
    """Render the assistant's message on the left without a chat bubble."""
    with st.container(
        horizontal=True,
        horizontal_alignment="left",
        key=f"omnix-assistant-message-{index}",
    ):
        st.markdown(":material/auto_awesome:")
        with st.container():
            st.markdown(content)
            message_actions(content, index, show_regenerate)


def message_actions(
    content: str, index: int | str, show_regenerate: bool = False
) -> None:
    """Copy and regenerate, using only native widgets.

    Copy is a popover holding ``st.code``, which ships its own clipboard
    button. The previous implementation embedded an iframe per message —
    every one a separate document to load, which is why long conversations
    crawled. ``type="tertiary"`` keeps both controls borderless so they sit
    quietly under the text instead of competing with it.
    """
    with st.container(horizontal=True, gap="small"):
        with st.popover(
            "Copy",
            icon=":material/content_copy:",
            type="tertiary",
        ):
            st.caption("Use the copy icon in the corner of the block below.")
            st.code(content, language=None, wrap_lines=True)
        if show_regenerate:
            if st.button(
                "Retry",
                icon=":material/refresh:",
                key=f"omnix-retry-{index}",
                type="tertiary",
                help="Generate a different answer to the same question",
            ):
                st.session_state.regenerate_response = True
                st.rerun()


def render_copy_button(text: str, key: str | None = None, align: str = "left") -> None:
    """Standalone copy control.

    Retained because other modules import it. ``align`` is accepted and
    ignored; alignment is now the caller's job via container layout.
    """
    if not text:
        return
    with st.popover(
        "Copy",
        icon=":material/content_copy:",
        type="tertiary",
    ):
        st.code(text, language=None, wrap_lines=True)


# ─────────────────────────────────────────────────────────────
#  Attachments
# ─────────────────────────────────────────────────────────────

def render_attachment_bar(attachments: dict) -> None:
    """Show what the model can currently see.

    Worth the space: without it there is no way to tell whether an upload
    registered, and a question about "the document" silently becomes a
    question about nothing.
    """
    present = [(kind, f) for kind, f in attachments.items() if f is not None]
    if not present:
        return

    with st.container(horizontal=True, gap="small"):
        for kind, file in present:
            icon, color = _ATTACHMENT_ICONS.get(kind, ("attach_file", "gray"))
            st.badge(_file_label(file), icon=f":material/{icon}:", color=color)


def _file_label(file: object) -> str:
    name = getattr(file, "name", str(file))
    size = getattr(file, "size", None)
    if isinstance(size, (int, float)) and size > 0:
        return f"{name} · {_human_size(size)}"
    return str(name)


def _human_size(num: float) -> str:
    for unit in ("B", "KB", "MB"):
        if num < 1024 or unit == "MB":
            return f"{num:.0f} {unit}" if unit == "B" else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} MB"


# ─────────────────────────────────────────────────────────────
#  Welcome screen
# ─────────────────────────────────────────────────────────────

def render_welcome_screen() -> None:
    """Shown when the conversation is empty.

    Deliberately quiet: one statement, one row of starting points. The
    workspace switcher above already advertises what the app can do, so
    repeating it here as a grid of cards would be the third time.
    """
    name = (st.session_state.get("set_user_name") or "").strip()

    st.space("medium")
    ui.hero(
        f"Hello, {name}" if name else "Omnix",
        "Ask a question, or attach a document, image, or project and "
        "ask about that instead.",
    )
    st.space("medium")

    ui.eyebrow("Try asking")
    with st.container(horizontal=True, gap="small", key="omnix-suggest"):
        for i, text in enumerate(SUGGESTIONS):
            # Buttons rather than st.pills: a button reports True only on the
            # run it was clicked. A selection widget stays selected, so a
            # failed request would resubmit the same prompt on every rerun.
            if st.button(text, key=f"omnix-sugg-{i}"):
                st.session_state.quick_action_prompt = text
                st.rerun()


def show_chat_history(messages: list[dict]) -> None:
    """Render the whole conversation, or the welcome screen if it's empty."""
    if not messages:
        render_welcome_screen()
        return

    last = len(messages) - 1
    for index, message in enumerate(messages):
        content = message.get("content") or ""
        if message.get("role") == "user":
            render_user_message(content, index)
        else:
            render_assistant_message(
                content, index, show_regenerate=(index == last)
            )


def inject_main_chat_css() -> None:
    """Deprecated. Styling now lives in config.toml and ``ui.apply_chrome``."""
    return
