from database import get_connection


def save_memory(key, value):
    """
    Save or update a memory.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_memory (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)

    cursor.execute("""
        INSERT OR REPLACE INTO user_memory
        (key, value)
        VALUES (?, ?)
    """, (key, value))

    conn.commit()
    conn.close()


def get_memory():
    """
    Return all saved memories.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT key, value
        FROM user_memory
    """)

    rows = cursor.fetchall()

    conn.close()

    return {
        key: value
        for key, value in rows
    }


def clear_memory():
    """
    Delete all entries from the user_memory table.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM user_memory")

    conn.commit()
    conn.close()


def delete_memory_key(key):
    """
    Delete a single memory entry by key.
    """

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM user_memory WHERE key = ?", (key,))

    conn.commit()
    conn.close()