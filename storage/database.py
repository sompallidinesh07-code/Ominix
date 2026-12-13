"""Persistence for Omnix using Firebase Realtime Database."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Mapping
from typing import Any, Callable

from storage import db_local
from auth import get_current_user
from core.config import FIREBASE_CONFIG, FIREBASE_SERVICE_ACCOUNT_JSON
from streamlit.errors import StreamlitSecretNotFoundError

logger = logging.getLogger(__name__)
_backend: str | None = None
_backend_detail = ""
_root: Any = None


def _firebase_service_account(st: Any) -> dict[str, Any]:
    try:
        account = st.secrets["firebase"]
    except (KeyError, StreamlitSecretNotFoundError) as secrets_error:
        if not FIREBASE_SERVICE_ACCOUNT_JSON:
            raise RuntimeError(
                "Set [firebase] in .streamlit/secrets.toml or "
                "FIREBASE_SERVICE_ACCOUNT_JSON in the host's secrets"
            ) from secrets_error
        try:
            account = json.loads(FIREBASE_SERVICE_ACCOUNT_JSON)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "FIREBASE_SERVICE_ACCOUNT_JSON must contain valid JSON"
            ) from exc

    if not isinstance(account, Mapping):
        raise RuntimeError("Firebase service-account settings must be a JSON object")
    return dict(account)


def _try_realtime_database() -> Any:
    import streamlit as st

    try:
        import firebase_admin
        from firebase_admin import credentials, db
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "firebase-admin is not installed. Run: pip install firebase-admin"
        ) from exc

    database_url = FIREBASE_CONFIG["databaseURL"]
    current_app = firebase_admin._apps.get("[DEFAULT]")
    if current_app and current_app.options.get("databaseURL") != database_url:
        firebase_admin.delete_app(current_app)

    if not firebase_admin._apps:
        creds = _firebase_service_account(st)
        project_id = FIREBASE_CONFIG["projectId"] or creds.get("project_id")
        if not database_url or not project_id:
            raise RuntimeError(
                "Set FIREBASE_DATABASE_URL and FIREBASE_PROJECT_ID in the host secrets"
            )
        firebase_admin.initialize_app(
            credentials.Certificate(creds),
            {
                "projectId": project_id,
                "databaseURL": database_url,
            },
        )

    root = db.reference("/")
    root.child("users").get()
    return root


def _resolve() -> str:
    global _backend, _backend_detail, _root
    if _backend is not None:
        return _backend
    try:
        _root = _try_realtime_database()
        _backend = "realtime_database"
        _backend_detail = "Synced to Firebase Realtime Database"
        logger.info("Storage backend: Firebase Realtime Database")
    except Exception as exc:
        _backend = "local"
        _backend_detail = f"Local file — {exc}"
        logger.warning("Firebase Realtime Database unavailable, using local store: %s", exc)
    return _backend


def _degrade(exc: Exception) -> None:
    global _backend, _backend_detail
    if _backend != "local":
        logger.warning("Firebase call failed, switching to local store: %s", exc)
        _backend = "local"
        _backend_detail = f"Local file — Firebase error: {exc}"


def get_backend() -> tuple[str, str]:
    _resolve()
    return _backend or "local", _backend_detail


def _user_id() -> str:
    try:
        user = get_current_user()
        if user and user.get("id"):
            return str(user["id"])
    except Exception:
        pass

    # A shared "default_user" bucket meant two unrelated sessions could read
    # each other's local chats. Fall back to a per-session id instead.
    try:
        import uuid

        import streamlit as st

        return str(st.session_state.setdefault("local_user_id", f"local-{uuid.uuid4()}"))
    except Exception:
        return "default_user"


def _dispatch(remote: Callable[[], Any], local: Callable[[], Any]) -> Any:
    if _resolve() == "realtime_database":
        try:
            return remote()
        except Exception as exc:
            _degrade(exc)
    return local()


def _user_ref(user_id: str):
    return _root.child("users").child(user_id)


def _chat_ref(user_id: str, chat_id: str):
    return _user_ref(user_id).child("chats").child(chat_id)


def save_chat(chat_id: str, title: str) -> bool:
    uid = _user_id()

    def remote():
        ref = _chat_ref(uid, chat_id)
        existing = ref.get() or {}
        now = time.time()
        ref.update(
            {
                "title": title,
                "updated_at": now,
                "pinned": bool(existing.get("pinned", False)),
                "created_at": existing.get("created_at", now),
            }
        )
        return True

    return _dispatch(remote, lambda: db_local.save_chat(uid, chat_id, title))


def save_message(chat_id: str, role: str, content: str) -> bool:
    uid = _user_id()

    def remote():
        _chat_ref(uid, chat_id).child("messages").push(
            {"role": role, "content": content, "timestamp": time.time()}
        )
        return True

    return _dispatch(remote, lambda: db_local.save_message(uid, chat_id, role, content))


def load_chat() -> list[dict]:
    uid = _user_id()

    def remote():
        raw_chats = _user_ref(uid).child("chats").get() or {}
        chats = [
            {
                "id": chat_id,
                "title": data.get("title") or "Untitled chat",
                "pinned": bool(data.get("pinned", False)),
                "_created": data.get("created_at", 0),
            }
            for chat_id, data in raw_chats.items()
            if isinstance(data, dict)
        ]
        chats.sort(key=lambda chat: (not chat["pinned"], -float(chat["_created"] or 0)))
        return [
            {key: value for key, value in chat.items() if key != "_created"}
            for chat in chats
        ]

    return _dispatch(remote, lambda: db_local.load_chat(uid))


def load_messages(chat_id: str) -> list[dict]:
    uid = _user_id()

    def remote():
        raw_messages = _chat_ref(uid, chat_id).child("messages").get() or {}
        messages = [
            data
            for data in raw_messages.values()
            if isinstance(data, dict) and data.get("role") and data.get("content") is not None
        ]
        messages.sort(key=lambda message: float(message.get("timestamp", 0)))
        return [{"role": item["role"], "content": item["content"]} for item in messages]

    return _dispatch(remote, lambda: db_local.load_messages(uid, chat_id))


def delete_chat(chat_id: str) -> bool:
    uid = _user_id()

    def remote():
        _chat_ref(uid, chat_id).delete()
        return True

    return _dispatch(remote, lambda: db_local.delete_chat(uid, chat_id))


def rename_chat(chat_id: str, title: str) -> bool:
    uid = _user_id()

    def remote():
        _chat_ref(uid, chat_id).update({"title": title, "updated_at": time.time()})
        return True

    return _dispatch(remote, lambda: db_local.rename_chat(uid, chat_id, title))


def pin_chat(chat_id: str, pinned: bool) -> bool:
    uid = _user_id()

    def remote():
        _chat_ref(uid, chat_id).update({"pinned": bool(pinned)})
        return True

    return _dispatch(remote, lambda: db_local.pin_chat(uid, chat_id, pinned))


def replace_last_assistant_message(chat_id: str, new_content: str) -> bool:
    uid = _user_id()

    def remote():
        ref = _chat_ref(uid, chat_id).child("messages")
        raw_messages = ref.get() or {}
        candidates = [
            (key, data)
            for key, data in raw_messages.items()
            if isinstance(data, dict) and data.get("role") == "assistant"
        ]
        if not candidates:
            return False
        key, _ = max(candidates, key=lambda item: float(item[1].get("timestamp", 0)))
        ref.child(key).update({"content": new_content})
        return True

    return _dispatch(
        remote,
        lambda: db_local.replace_last_assistant_message(uid, chat_id, new_content),
    )


def _memory_ref(user_id: str, key: str):
    return _user_ref(user_id).child("memories").child(key)


def save_memory(key: str, value: str) -> bool:
    uid = _user_id()

    def remote():
        _memory_ref(uid, key).set({"value": value})
        return True

    return _dispatch(remote, lambda: db_local.save_memory(uid, key, value))


def load_memory() -> dict[str, str]:
    uid = _user_id()

    def remote():
        raw_memory = _user_ref(uid).child("memories").get() or {}
        return {
            key: data.get("value", "")
            for key, data in raw_memory.items()
            if isinstance(data, dict)
        }

    return _dispatch(remote, lambda: db_local.load_memory(uid))


def clear_memory() -> bool:
    uid = _user_id()

    def remote():
        _user_ref(uid).child("memories").delete()
        return True

    return _dispatch(remote, lambda: db_local.clear_memory(uid))


def delete_memory_key(key: str) -> bool:
    uid = _user_id()

    def remote():
        _memory_ref(uid, key).delete()
        return True

    return _dispatch(remote, lambda: db_local.delete_memory_key(uid, key))