"""Chat state: the session's view of conversations, backed by ``database``.

Messages are loaded per conversation on first open rather than for every
conversation at startup — the previous version made one query per chat before
the first paint, so opening the app with thirty chats meant thirty round trips
to the database.

Conversations are also written only once they contain a message. Every page
load used to create and persist an empty "New chat"; open the app a few times
and the sidebar fills with identical empty rows that have to be deleted by
hand.

And the accessors no longer assume state is coherent. ``get_messages`` used to
index straight into ``st.session_state.chats[current_chat]``, which raised a
KeyError whenever the current chat had been deleted, renamed away, or never
created — the most common way this app crashed on load.
"""

from __future__ import annotations

import uuid

import streamlit as st

from storage.database import (
    delete_chat as sb_delete_chat,
    load_chat,
    load_messages,
    pin_chat as sb_pin_chat,
    rename_chat as sb_rename_chat,
    replace_last_assistant_message as sb_replace_last_assistant_message,
    save_chat as sb_save_chat,
    save_message as sb_save_message,
)

NEW_CHAT_TITLE = "New chat"
TITLE_LIMIT = 42


# ─────────────────────────────────────────────────────────────
#  Setup
# ─────────────────────────────────────────────────────────────

def initialize_chat() -> None:
    """Load the chat list once per session."""
    if "chats" in st.session_state:
        return

    st.session_state.chats = {}

    try:
        stored = load_chat()
    except Exception as exc:  # storage is already defensive; this is the net
        stored = []
        st.session_state["_chat_load_error"] = str(exc)

    for chat in stored:
        chat_id = chat.get("id")
        if not chat_id:
            continue
        st.session_state.chats[chat_id] = {
            "title": chat.get("title") or NEW_CHAT_TITLE,
            "messages": [],
            "pinned": bool(chat.get("pinned", False)),
            "loaded": False,  # messages fetched on first open
            "persisted": True,
        }

    if st.session_state.chats:
        st.session_state.current_chat = next(iter(st.session_state.chats))
        _ensure_loaded(st.session_state.current_chat)
    else:
        new_chat()


def reset_session_state() -> None:
    """Drop everything tied to the signed-in identity.

    Called on sign-out. Without it the cached chat list survives into the next
    account's session, which is how one user could see another's conversations
    after a sign-out/sign-in in the same browser tab.
    """
    for key in (
        "chats",
        "current_chat",
        "vector_store",
        "pdf_id",
        "pdf_sig",
        "pdf_page",
        "quick_action_prompt",
        "voice_prompt",
        "regenerate_response",
        "show_settings",
        "workspace_mode",
        "_confirm_delete",
        "_confirm_wipe",
    ):
        st.session_state.pop(key, None)


def _ensure_loaded(chat_id: str) -> None:
    """Fetch a conversation's messages the first time it is opened."""
    chat = st.session_state.chats.get(chat_id)
    if not chat or chat.get("loaded"):
        return

    try:
        chat["messages"] = [
            {"role": m.get("role"), "content": m.get("content")}
            for m in load_messages(chat_id)
            if m.get("role") and m.get("content") is not None
        ]
    except Exception:
        chat["messages"] = []
    chat["loaded"] = True


def current_chat_id() -> str:
    """The open conversation, repairing state if it points at nothing."""
    chats = st.session_state.setdefault("chats", {})
    chat_id = st.session_state.get("current_chat")

    if chat_id in chats:
        return chat_id

    if chats:
        chat_id = next(iter(chats))
        st.session_state.current_chat = chat_id
        return chat_id

    return new_chat()


def get_current_chat() -> dict:
    chat_id = current_chat_id()
    _ensure_loaded(chat_id)
    return st.session_state.chats[chat_id]


def get_messages() -> list[dict]:
    return get_current_chat()["messages"]


# ─────────────────────────────────────────────────────────────
#  Mutations
# ─────────────────────────────────────────────────────────────

def new_chat() -> str:
    """Create an empty conversation and open it. Returns its id.

    Nothing is written to storage yet: an empty conversation has no value, and
    saving it here is what littered the sidebar. The first user message
    persists it (see ``save_message``).
    """
    chat_id = str(uuid.uuid4())
    st.session_state.setdefault("chats", {})

    # Newest first, matching how the list is ordered everywhere else.
    st.session_state.chats = {
        chat_id: {
            "title": NEW_CHAT_TITLE,
            "messages": [],
            "pinned": False,
            "loaded": True,
            "persisted": False,
        },
        **st.session_state.chats,
    }
    st.session_state.current_chat = chat_id
    return chat_id


def save_message(role: str, content: str) -> None:
    chat_id = current_chat_id()
    chat = st.session_state.chats[chat_id]
    chat["messages"].append({"role": role, "content": content})

    if role == "user" and chat["title"] == NEW_CHAT_TITLE:
        chat["title"] = _title_from(content)

    if not chat.get("persisted", True):
        sb_save_chat(chat_id, chat["title"])
        chat["persisted"] = True

    sb_save_message(chat_id, role, content)


def _title_from(text: str) -> str:
    """Name a conversation after its opening question, cut at a word break."""
    clean = " ".join((text or "").split())
    if not clean:
        return NEW_CHAT_TITLE
    if len(clean) <= TITLE_LIMIT:
        return clean
    cut = clean[:TITLE_LIMIT].rsplit(" ", 1)[0]
    return f"{cut or clean[:TITLE_LIMIT]}…"


def switch_chat(chat_id: str) -> None:
    if chat_id in st.session_state.get("chats", {}):
        st.session_state.current_chat = chat_id
        _ensure_loaded(chat_id)


def delete_chat(chat_id: str) -> None:
    """Delete a conversation, always leaving one open."""
    chats = st.session_state.get("chats", {})
    if chat_id not in chats:
        return

    if chats[chat_id].get("persisted", True):
        sb_delete_chat(chat_id)
    del chats[chat_id]

    if chats:
        if st.session_state.get("current_chat") == chat_id:
            st.session_state.current_chat = next(iter(chats))
            _ensure_loaded(st.session_state.current_chat)
    else:
        new_chat()


def rename_chat(chat_id: str, new_title: str) -> None:
    title = " ".join((new_title or "").split())
    chat = st.session_state.get("chats", {}).get(chat_id)
    if not title or chat is None:
        return
    chat["title"] = title
    if chat.get("persisted", True):
        sb_rename_chat(chat_id, title)


def pin_chat(chat_id: str) -> None:
    chat = st.session_state.get("chats", {}).get(chat_id)
    if not chat:
        return
    chat["pinned"] = not chat.get("pinned", False)
    if chat.get("persisted", True):
        sb_pin_chat(chat_id, chat["pinned"])


def replace_last_assistant_message(new_content: str) -> bool:
    for message in reversed(get_messages()):
        if message["role"] == "assistant":
            message["content"] = new_content
            chat_id = current_chat_id()
            chat = st.session_state.chats[chat_id]
            if chat.get("persisted", True):
                sb_replace_last_assistant_message(chat_id, new_content)
            return True
    return False


def get_last_user_prompt() -> str | None:
    for message in reversed(get_messages()):
        if message["role"] == "user":
            return message["content"]
    return None


# ─────────────────────────────────────────────────────────────
#  Listing
# ─────────────────────────────────────────────────────────────

def get_chat_ids() -> list[str]:
    """Pinned conversations first, insertion order otherwise."""
    chats = st.session_state.get("chats", {})
    return sorted(chats, key=lambda cid: not chats[cid].get("pinned", False))


def search_chats(query: str) -> list[str]:
    """Match on title, and on message text for conversations already open."""
    if not query or not query.strip():
        return get_chat_ids()

    needle = query.strip().lower()
    chats = st.session_state.get("chats", {})
    matches = []
    for chat_id in get_chat_ids():
        chat = chats[chat_id]
        if needle in chat.get("title", "").lower():
            matches.append(chat_id)
            continue
        if any(
            needle in (m.get("content") or "").lower()
            for m in chat.get("messages", [])
        ):
            matches.append(chat_id)
    return matches
