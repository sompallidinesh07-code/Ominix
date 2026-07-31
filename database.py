import sqlite3


DB_NAME = "mini_gemini.db"


def get_connection():

    return sqlite3.connect(DB_NAME)


def initialize_database():

    conn = get_connection()

    cursor = conn.cursor()
    

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chats (

            id TEXT PRIMARY KEY,

            title TEXT,

            pinned INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            chat_id TEXT,

            role TEXT,

            content TEXT,

            FOREIGN KEY(chat_id)
            REFERENCES chats(id)
        )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_memory (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    


    conn.commit()

    conn.close()
def save_chat(chat_id, title):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT OR REPLACE INTO chats(id, title)
        VALUES(?, ?)
        """,
        (chat_id, title)
    )

    conn.commit()
    conn.close()


def save_message_db(chat_id, role, content):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO messages(chat_id, role, content)
        VALUES(?, ?, ?)
        """,
        (chat_id, role, content)
    )

    conn.commit()
    conn.close()
def load_chats():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, title, pinned FROM chats"
    )

    chats = cursor.fetchall()

    conn.close()

    return chats


def load_messages(chat_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT role, content
        FROM messages
        WHERE chat_id = ?
        ORDER BY id
        """,
        (chat_id,)
    )

    messages = cursor.fetchall()

    conn.close()

    return messages
def delete_chat_db(chat_id):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM messages WHERE chat_id=?",
        (chat_id,)
    )

    cursor.execute(
        "DELETE FROM chats WHERE id=?",
        (chat_id,)
    )

    conn.commit()

    conn.close()
def rename_chat_db(chat_id, title):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE chats
        SET title = ?
        WHERE id = ?
        """,
        (title, chat_id)
    )

    conn.commit()

    conn.close()
def upgrade_database():

    conn = get_connection()

    cursor = conn.cursor()

    try:

        cursor.execute(
            "ALTER TABLE chats ADD COLUMN pinned INTEGER DEFAULT 0"
        )

    except:

        pass

    conn.commit()

    conn.close()
def pin_chat_db(chat_id, pinned):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        UPDATE chats
        SET pinned = ?
        WHERE id = ?
        """,
        (pinned, chat_id)
    )

    conn.commit()

    conn.close()
def replace_last_assistant_message_db(
    chat_id,
    new_content
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id
        FROM messages
        WHERE chat_id = ?
        AND role = 'assistant'
        ORDER BY id DESC
        LIMIT 1
        """,
        (chat_id,)
    )

    result = cursor.fetchone()

    if result:

        message_id = result[0]

        cursor.execute(
            """
            UPDATE messages
            SET content = ?
            WHERE id = ?
            """,
            (
                new_content,
                message_id
            )
        )

    conn.commit()
    conn.close()