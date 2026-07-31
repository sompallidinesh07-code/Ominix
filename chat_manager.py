import streamlit as st
import uuid
from database import (
    save_chat,
    save_message_db,
    load_chats,
    load_messages,
    delete_chat_db,
    rename_chat_db,
    pin_chat_db,
    replace_last_assistant_message_db
)


def initialize_chat():

    if "chats" in st.session_state:
        return

    st.session_state.chats = {}

    chats = load_chats()

    if chats:

        for chat_id, title, pinned in chats:

            st.session_state.chats[chat_id] = {
                "title": title,
                "messages": [],
                "pinned": bool(pinned)
            }

            messages = load_messages(chat_id)

            for role, content in messages:

                st.session_state.chats[chat_id]["messages"].append(
                    {
                        "role": role,
                        "content": content
                    }
                )

        st.session_state.current_chat = chats[0][0]

    else:

        new_chat()
def get_messages():

    return st.session_state.chats[
        st.session_state.current_chat
    ]["messages"]

def save_message(role, content):

    chat = st.session_state.chats[
        st.session_state.current_chat
    ]

    chat["messages"].append(
        {
            "role": role,
            "content": content
        }
    )

    save_message_db(
        st.session_state.current_chat,
        role,
        content
    )

    if role == "user" and chat["title"] == "New Chat":

        chat["title"] = content[:30]

        save_chat(
            st.session_state.current_chat,
            chat["title"]
        )


def new_chat():

    chat_id = str(uuid.uuid4())

    st.session_state.chats[chat_id] = {
        "title": "New Chat",
        "messages": [],
        "pinned": False
    }

    st.session_state.current_chat = chat_id

    save_chat(
        chat_id,
        "New Chat"
    )

def get_chat_ids():

    chats = sorted(
        st.session_state.chats.items(),
        key=lambda x: (
            not x[1].get("pinned", False)
        )
    )

    return [chat_id for chat_id, _ in chats]


def switch_chat(chat_id):

    st.session_state.current_chat = chat_id
def delete_chat(chat_id):

    if len(st.session_state.chats) == 1:
        return

    delete_chat_db(chat_id)

    del st.session_state.chats[chat_id]

    st.session_state.current_chat = list(
        st.session_state.chats.keys()
    )[0]
def rename_chat(chat_id, new_title):

    if not new_title.strip():
        return

    st.session_state.chats[chat_id]["title"] = new_title

    rename_chat_db(
        chat_id,
        new_title
    )
def search_chats(query):

    if not query:
        return get_chat_ids()

    result = []

    query = query.lower()

    for chat_id, chat in st.session_state.chats.items():

        if query in chat["title"].lower():

            result.append(chat_id)

    return result
def pin_chat(chat_id):

    chat = st.session_state.chats[chat_id]

    current = chat.get("pinned", False)

    chat["pinned"] = not current

    pin_chat_db(
        chat_id,
        int(chat["pinned"])
    )
def get_last_user_prompt():

    messages = get_messages()

    for message in reversed(messages):

        if message["role"] == "user":

            return message["content"]

    return None
def replace_last_assistant_message(new_content):

    messages = get_messages()

    for message in reversed(messages):

        if message["role"] == "assistant":

            message["content"] = new_content

            replace_last_assistant_message_db(
                st.session_state.current_chat,
                new_content
            )

            return True

    return False