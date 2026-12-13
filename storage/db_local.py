"""Local SQLite store for chats, messages and memories.

Used as Omnix's offline backend: when Firestore is unreachable — no
``firebase-admin`` installed, missing credentials, or no network — the app
keeps working against this file instead of failing to start.

The public functions mirror ``database.py`` exactly, so the two backends are
interchangeable.
"""

from __future__ import annotations

import os
import sqlite3
import threading
import time
from typing import Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "omnix_local.db")

_lock = threading.Lock()
_conn: sqlite3.Connection | None = None


def _connect() -> sqlite3.Connection:
    """Return the shared connection, creating the schema on first use."""
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.executescript(
            """
            PRAGMA journal_mode=WAL;

            CREATE TABLE IF NOT EXISTS chats (
                id         TEXT PRIMARY KEY,
                user_id    TEXT NOT NULL,
                title      TEXT NOT NULL DEFAULT 'New chat',
                pinned     INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id    TEXT NOT NULL,
                user_id    TEXT NOT NULL,
                role       TEXT NOT NULL,
                content    TEXT NOT NULL,
                created_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS memories (
                user_id TEXT NOT NULL,
                key     TEXT NOT NULL,
                value   TEXT NOT NULL,
                PRIMARY KEY (user_id, key)
            );

            CREATE INDEX IF NOT EXISTS idx_chats_user
                ON chats (user_id, pinned DESC, created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_messages_chat
                ON messages (chat_id, id);
            """
        )
        _conn.commit()
    return _conn


def _run(sql: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    with _lock:
        conn = _connect()
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
        conn.commit()
        return rows


# ─────────────────────────────────────────────────────────────
#  Chats
# ─────────────────────────────────────────────────────────────

def save_chat(user_id: str, chat_id: str, title: str) -> bool:
    """Insert a chat, or update just its title if it already exists.

    Deliberately leaves ``pinned`` alone on update so re-saving a title
    cannot silently unpin a conversation.
    """
    _run(
        """
        INSERT INTO chats (id, user_id, title, pinned, created_at)
        VALUES (?, ?, ?, 0, ?)
        ON CONFLICT(id) DO UPDATE SET title = excluded.title
        """,
        (chat_id, user_id, title, time.time()),
    )
    return True


def save_message(user_id: str, chat_id: str, role: str, content: str) -> bool:
    _run(
        """
        INSERT INTO messages (chat_id, user_id, role, content, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (chat_id, user_id, role, content, time.time()),
    )
    return True


def load_chat(user_id: str) -> list[dict]:
    rows = _run(
        """
        SELECT id, title, pinned FROM chats
        WHERE user_id = ?
        ORDER BY pinned DESC, created_at DESC
        """,
        (user_id,),
    )
    return [
        {"id": r["id"], "title": r["title"], "pinned": bool(r["pinned"])}
        for r in rows
    ]


def load_messages(user_id: str, chat_id: str) -> list[dict]:
    # Scoped by user_id as well as chat_id: a chat id should never be enough on
    # its own to read another account's messages out of the local database.
    rows = _run(
        """
        SELECT role, content FROM messages
        WHERE chat_id = ? AND user_id = ?
        ORDER BY id ASC
        """,
        (chat_id, user_id),
    )
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def delete_chat(user_id: str, chat_id: str) -> bool:
    _run(
        "DELETE FROM messages WHERE chat_id = ? AND user_id = ?",
        (chat_id, user_id),
    )
    _run("DELETE FROM chats WHERE id = ? AND user_id = ?", (chat_id, user_id))
    return True


def rename_chat(user_id: str, chat_id: str, title: str) -> bool:
    _run(
        "UPDATE chats SET title = ? WHERE id = ? AND user_id = ?",
        (title, chat_id, user_id),
    )
    return True


def pin_chat(user_id: str, chat_id: str, pinned: bool) -> bool:
    _run(
        "UPDATE chats SET pinned = ? WHERE id = ? AND user_id = ?",
        (1 if pinned else 0, chat_id, user_id),
    )
    return True


def replace_last_assistant_message(user_id: str, chat_id: str, new_content: str) -> bool:
    rows = _run(
        """
        SELECT id FROM messages
        WHERE chat_id = ? AND user_id = ? AND role = 'assistant'
        ORDER BY id DESC LIMIT 1
        """,
        (chat_id, user_id),
    )
    if not rows:
        return False
    _run(
        "UPDATE messages SET content = ? WHERE id = ? AND user_id = ?",
        (new_content, rows[0]["id"], user_id),
    )
    return True


# ─────────────────────────────────────────────────────────────
#  Memories
# ─────────────────────────────────────────────────────────────

def save_memory(user_id: str, key: str, value: str) -> bool:
    _run(
        """
        INSERT INTO memories (user_id, key, value) VALUES (?, ?, ?)
        ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value
        """,
        (user_id, key, value),
    )
    return True


def load_memory(user_id: str) -> dict[str, str]:
    rows = _run("SELECT key, value FROM memories WHERE user_id = ?", (user_id,))
    return {r["key"]: r["value"] for r in rows}


def clear_memory(user_id: str) -> bool:
    _run("DELETE FROM memories WHERE user_id = ?", (user_id,))
    return True


def delete_memory_key(user_id: str, key: str) -> bool:
    _run("DELETE FROM memories WHERE user_id = ? AND key = ?", (user_id, key))
    return True
