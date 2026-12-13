"""The sidebar: identity, model choice, conversations, and input sources.

Rewritten around native components. The previous version carried ~250 lines of
glassmorphism CSS, most of it inert: rules like ``.chat-card-btn .stButton >
button`` relied on ``st.markdown("<div class='chat-card-btn'>")`` wrapping the
widgets that followed, which is not how Streamlit builds its DOM — each element
gets its own container, so the wrapper closed before the button appeared.
Colours now come from ``.streamlit/config.toml`` and the small stylesheet in
``ui.py``.

Two behavioural fixes worth noting. Per-chat export is gone: ``export_txt`` and
friends read the *open* conversation, so the panel under chat X happily
exported chat Y. Export now lives in one place and says which chat it acts on.
And the PDF is built only when asked for, cached on the conversation's
contents, instead of on every rerun that left the panel open.
"""

from __future__ import annotations

import streamlit as st

from ui import ui
from chat.chat_manager import (
    delete_chat,
    new_chat,
    pin_chat,
    rename_chat,
    search_chats,
    switch_chat,
)

PROVIDERS = ["Auto", "Gemini", "Groq"]

UPLOAD_TYPES = [
    "pdf", "png", "jpg", "jpeg", "py", "java", "js", "ts",
    "c", "cpp", "h", "hpp", "html", "css", "sql", "json",
    "txt", "md", "zip",
]


def inject_glassmorphism_css() -> None:
    """Kept so older call sites don't break. Styling lives in ui.py now."""


# ─────────────────────────────────────────────────────────────
#  Export
# ─────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def _pdf_bytes(_signature: tuple) -> bytes | None:
    """Build the PDF once per conversation state.

    The signature is the conversation's contents, so the cache invalidates
    when a message is added and stays warm across reruns. Returns None if
    reportlab isn't installed.
    """
    from features.export_chat import export_pdf

    try:
        return export_pdf()
    except ImportError:
        return None


def _export_panel() -> None:
    from chat.chat_manager import get_current_chat, get_messages

    chat = get_current_chat()
    messages = get_messages()
    stem = "".join(
        ch if ch.isalnum() or ch in "-_" else "-"
        for ch in (chat.get("title") or "conversation").lower()
    ).strip("-") or "conversation"

    with st.popover(
        "Export",
        icon=":material/download:",
        width="stretch",
        disabled=not messages,
    ):
        st.caption(f"Exporting **{chat.get('title', 'this chat')}** — "
                   f"{len(messages)} message{'s' if len(messages) != 1 else ''}.")

        from features.export_chat import export_markdown, export_txt

        st.download_button(
            "Plain text",
            data=export_txt(),
            file_name=f"{stem}.txt",
            mime="text/plain",
            icon=":material/description:",
            width="stretch",
            key="omnix-export-txt",
        )
        st.download_button(
            "Markdown",
            data=export_markdown(),
            file_name=f"{stem}.md",
            mime="text/markdown",
            icon=":material/code:",
            width="stretch",
            key="omnix-export-md",
        )

        signature = tuple((m.get("role"), m.get("content")) for m in messages)
        pdf = _pdf_bytes(signature)
        if pdf is None:
            st.caption("PDF export needs reportlab — `pip install reportlab`.")
        else:
            st.download_button(
                "PDF",
                data=pdf,
                file_name=f"{stem}.pdf",
                mime="application/pdf",
                icon=":material/picture_as_pdf:",
                width="stretch",
                key="omnix-export-pdf",
            )


# ─────────────────────────────────────────────────────────────
#  Conversation list
# ─────────────────────────────────────────────────────────────

def _chat_row(chat_id: str, chat: dict, is_open: bool) -> None:
    title = chat.get("title") or "Untitled"
    pinned = bool(chat.get("pinned"))

    with st.container(horizontal=True, gap="small", vertical_alignment="center"):
        # The open conversation keeps its border; the rest stay borderless, so
        # the list reads as one selected row rather than a wall of buttons.
        if st.button(
            title,
            key=f"omnix-chat-{chat_id}",
            width="stretch",
            type="secondary" if is_open else "tertiary",
            icon=":material/push_pin:" if pinned else None,
            help=title,
        ):
            switch_chat(chat_id)
            st.rerun()

        with st.popover(
            "",
            icon=":material/more_horiz:",
            help="Rename, pin, or delete",
        ):
            st.caption(title)

            renamed = st.text_input(
                "Rename",
                value=title,
                key=f"omnix-rename-{chat_id}",
                label_visibility="collapsed",
                placeholder="Rename this chat",
            )
            if st.button("Save name", key=f"omnix-save-{chat_id}",
                         icon=":material/check:", width="stretch"):
                rename_chat(chat_id, renamed)
                st.rerun()

            if st.button(
                "Unpin" if pinned else "Pin to top",
                key=f"omnix-pin-{chat_id}",
                icon=":material/push_pin:",
                width="stretch",
            ):
                pin_chat(chat_id)
                st.rerun()

            if st.button("Delete", key=f"omnix-del-{chat_id}",
                         icon=":material/delete:", width="stretch"):
                st.session_state["_confirm_delete"] = chat_id
                st.rerun()

    # Confirmation sits outside the popover on purpose: a popover closes on
    # rerun, which would hide the question the moment it was asked.
    if st.session_state.get("_confirm_delete") == chat_id:
        with st.container(border=True):
            st.caption(f"Delete **{title}**? This can't be undone.")
            with st.container(horizontal=True, gap="small"):
                if st.button("Delete", key=f"omnix-del-yes-{chat_id}",
                             type="primary", width="stretch"):
                    st.session_state.pop("_confirm_delete", None)
                    delete_chat(chat_id)
                    st.rerun()
                if st.button("Keep", key=f"omnix-del-no-{chat_id}",
                             width="stretch"):
                    st.session_state.pop("_confirm_delete", None)
                    st.rerun()


def _chat_list() -> None:
    query = st.text_input(
        "Search conversations",
        key="omnix-search",
        placeholder="Search conversations",
        label_visibility="collapsed",
    )

    matches = search_chats(query)
    if not matches:
        st.caption("No conversation matches that.")
        return

    open_id = st.session_state.get("current_chat")
    chats = st.session_state.get("chats", {})

    with st.container(key="omnix-chatlist"):
        for chat_id in matches:
            chat = chats.get(chat_id)
            if chat:
                _chat_row(chat_id, chat, chat_id == open_id)


# ─────────────────────────────────────────────────────────────
#  Voice
# ─────────────────────────────────────────────────────────────

def _voice_button() -> None:
    """Dictation, if the user wants it and the machine can do it.

    ``speech_recognition`` and a working microphone are both optional, so the
    import happens here rather than at module scope — a machine without either
    still gets a working sidebar.
    """
    if not st.session_state.get("set_voice_in", True):
        return

    if not st.button("Speak", icon=":material/mic:", width="stretch",
                     key="omnix-speak",
                     help="Dictate a message instead of typing it"):
        return

    try:
        from features.voice_chat import last_error, speech_to_text
    except ImportError:
        st.caption("Dictation needs `pip install SpeechRecognition`.")
        return

    with st.spinner("Listening…"):
        heard = speech_to_text()

    if heard and heard.strip():
        st.session_state.voice_prompt = heard.strip()
        st.rerun()
    else:
        # The old version toasted the raw return value, so a failed
        # transcription showed the user the word "None".
        st.warning(f"Didn't catch that. {last_error()}".strip())


# ─────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────

def show_sidebar():
    """Draw the sidebar. Returns ``(provider, uploaded_file)``."""
    # Seeding before the widget exists is the supported way to give a keyed
    # widget its starting value; assigning after instantiation would raise.
    st.session_state.setdefault(
        "omnix-provider", st.session_state.get("set_def_model", "Auto")
    )

    with st.sidebar:
        with st.container(horizontal=True, vertical_alignment="center"):
            with st.container(key="omnix-mark-brand"):
                st.markdown(":material/auto_awesome:")
            with st.container(gap=None):
                st.html('<p class="omnix-head-title">Omnix</p>')
                st.html('<p class="omnix-head-sub">Multimodal workspace</p>')
            if st.button("", icon=":material/settings:", key="omnix-settings-toggle",
                         type="tertiary", help="Settings"):
                st.session_state.show_settings = not st.session_state.get(
                    "show_settings", False
                )
                st.rerun()

        provider = st.selectbox(
            "Model",
            PROVIDERS,
            key="omnix-provider",
            label_visibility="collapsed",
            help="Auto tries each provider in turn and uses the first that "
                 "answers.",
        )

        if st.button("New chat", icon=":material/add:", type="primary",
                     width="stretch", key="omnix-new-chat"):
            new_chat()
            st.rerun()

        ui.eyebrow("Conversations")
        _chat_list()

        ui.eyebrow("Attach")
        uploaded_file = st.file_uploader(
            "Attach a file",
            type=UPLOAD_TYPES,
            label_visibility="collapsed",
            help="A PDF, an image, a source file, or a zipped project.",
        )

        with st.container(horizontal=True, gap="small"):
            _voice_button()
            _export_panel()

        _footer()

    return provider, uploaded_file


def _footer() -> None:
    ui.eyebrow("Session")

    try:
        from storage.database import get_backend

        backend, detail = get_backend()
    except Exception:
        backend, detail = "local", "Local file"

    if backend == "realtime_database":
        st.caption(":material/cloud_done: Synced to Firebase Realtime Database")
    else:
        st.caption(f":material/save: Saved on this device — {detail}")

    try:
        from auth import get_current_user, sign_out

        user = get_current_user() or {}
    except Exception:
        user = {}

    if user.get("email"):
        st.caption(f":material/person: Signed in as {user['email']}")
    elif user.get("id"):
        st.caption(
            f":material/person_outline: Guest session `{str(user['id'])[:8]}`",
            help="Guest chats are kept in this deployment's local database. "
                 "Sign in to sync them across browsers.",
        )

    if user and st.button(
        "Sign out",
        icon=":material/logout:",
        width="stretch",
        key="omnix-sign-out",
        help="Sign out and clear this tab's chat state.",
    ):
        # State is cleared before the identity so the next run boots into the
        # sign-in gate with no conversations left over from this account.
        from chat.chat_manager import reset_session_state

        reset_session_state()
        sign_out()
        st.rerun()
