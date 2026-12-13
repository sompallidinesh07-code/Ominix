"""Settings.

The previous version had five tabs of controls, of which one — response
streaming — was actually read anywhere in the app. Theme, accent colour, font
size, chat width, timestamps, avatars, markdown and syntax-highlighting toggles
all saved to session state and were never consulted again.

Rather than keep switches that do nothing, this page now carries only settings
the app honours, and each one is wired to the code that reads it (noted per
control below). Colour and typography moved to ``.streamlit/config.toml``, which
is where Streamlit expects theming to live.

The reset button also used to crash. It assigned ``st.session_state[key]`` for
keys already bound to instantiated widgets, which raises StreamlitAPIException.
It now runs as an ``on_click`` callback — callbacks execute before the script
body, so the widgets for those keys don't exist yet and the write is legal.
"""

from __future__ import annotations

import json

import streamlit as st

from ui import ui
from chat.chat_manager import delete_chat, get_chat_ids, new_chat
from chat.memory_manager import clear_memory, delete_memory_key, get_memory

MODELS = ["Auto", "Gemini", "Groq"]

# Every key here is read somewhere in the app; the comment says where.
SETTING_DEFAULTS = {
    "set_user_name": "",        # chat_ui.render_welcome_screen
    "set_def_model": "Auto",    # sidebar.show_sidebar (seeds the picker)
    "set_temp": 0.7,            # llm_manager.generate_response
    "set_max_tokens": 2048,     # llm_manager.generate_response
    "set_streaming": True,      # streaming.stream_response
    "set_voice_in": True,       # sidebar._voice_button
    "set_voice_out": True,      # app.py (speaks the reply back)
    "set_preview_files": True,  # app.py (attachment bar)
}


def seed_settings() -> None:
    """Put defaults in session state without touching instantiated widgets.

    Safe to call from anywhere: ``setdefault`` never overwrites a value the
    user has already set, and seeding before a widget is created is the
    supported way to give a keyed widget its initial value.
    """
    for key, value in SETTING_DEFAULTS.items():
        st.session_state.setdefault(key, value)


def setting(key):
    """Read a setting, falling back to its default."""
    return st.session_state.get(key, SETTING_DEFAULTS.get(key))


def _reset_settings() -> None:
    """Restore defaults. Runs as a button callback, before widgets exist."""
    for key, value in SETTING_DEFAULTS.items():
        st.session_state[key] = value


def inject_settings_css() -> None:
    """Kept so older call sites don't break. Styling lives in ui.py now."""


# ─────────────────────────────────────────────────────────────
#  Page
# ─────────────────────────────────────────────────────────────

def show_settings_page() -> None:
    seed_settings()

    if st.button("Back to chat", icon=":material/arrow_back:", type="tertiary",
                 key="omnix-settings-back"):
        st.session_state.show_settings = False
        st.rerun()

    ui.page_header(
        "settings",
        "Settings",
        "Only settings the app actually reads. Colours and fonts come from "
        ".streamlit/config.toml.",
    )

    general, memory, voice, data = st.tabs(
        ["General", "Memory", "Voice", "Your data"]
    )

    with general:
        _general_tab()
    with memory:
        _memory_tab()
    with voice:
        _voice_tab()
    with data:
        _data_tab()


def _general_tab() -> None:
    ui.eyebrow("You")
    with st.container(border=True):
        st.text_input(
            "Name",
            key="set_user_name",
            placeholder="Optional",
            help="Used to greet you on the welcome screen. Nothing else.",
        )

    ui.eyebrow("Generation")
    with st.container(border=True):
        left, right = st.columns(2, gap="large")
        with left:
            st.selectbox(
                "Default model",
                MODELS,
                key="set_def_model",
                help="Which provider the sidebar picker starts on. Auto tries "
                     "each in turn and uses the first that answers.",
            )
            st.slider(
                "Temperature", 0.0, 1.0, step=0.05, key="set_temp",
                help="Low is repetitive and literal, high is loose and "
                     "inventive. 0.7 suits most questions.",
            )
        with right:
            st.select_slider(
                "Response limit",
                options=[512, 1024, 2048, 4096, 8192],
                key="set_max_tokens",
                format_func=lambda n: f"{n:,} tokens",
                help="A ceiling, not a target. Long answers cost more and "
                     "take longer to arrive.",
            )
            st.toggle(
                "Animate replies", key="set_streaming",
                help="Reveal answers word by word. Turn off to have them "
                     "appear at once.",
            )

        st.caption(
            "Temperature and the response limit are sent to the provider with "
            "every request."
        )


def _memory_tab() -> None:
    memories = get_memory() or {}

    ui.eyebrow("What Omnix remembers")

    if not memories:
        ui.empty_state(
            "psychology",
            "Nothing remembered yet",
            "Facts you mention in passing — your name, the stack you work in, "
            "how you like answers formatted — get saved here and added to "
            "later prompts.",
        )
        return

    st.caption(
        f"{len(memories)} item{'s' if len(memories) != 1 else ''}, included as "
        "context in every request."
    )

    for key, value in list(memories.items()):
        with st.container(border=True, horizontal=True,
                          vertical_alignment="center"):
            with st.container(gap=None):
                st.markdown(f"**{key}**")
                st.caption(str(value))
            if st.button("", icon=":material/delete:", type="tertiary",
                         key=f"omnix-mem-del-{key}", help=f"Forget {key}"):
                delete_memory_key(key)
                st.toast(f"Forgot {key}", icon=":material/delete:")
                st.rerun()

    if st.button("Forget everything", icon=":material/delete_sweep:",
                 key="omnix-mem-clear"):
        count = len(memories)
        clear_memory()
        st.toast(f"Cleared {count} item{'s' if count != 1 else ''}",
                 icon=":material/delete_sweep:")
        st.rerun()


def _voice_tab() -> None:
    ui.eyebrow("Speech")
    with st.container(border=True):
        st.toggle(
            "Dictation", key="set_voice_in",
            help="Show the Speak button in the sidebar.",
        )
        st.toggle(
            "Spoken replies", key="set_voice_out",
            help="Read answers aloud when the question was dictated.",
        )

    st.caption(
        "Dictation needs the SpeechRecognition package and a working "
        "microphone; on Linux it also needs PyAudio. Spoken replies use "
        "ElevenLabs and need ELEVENLABS_API_KEY. Both fail quietly if their "
        "dependency is missing — nothing else breaks."
    )


def _data_tab() -> None:
    chats = st.session_state.get("chats", {})

    ui.eyebrow("Where your chats live")
    try:
        from storage.database import get_backend

        backend, detail = get_backend()
    except Exception as exc:
        backend, detail = "local", str(exc)

    with st.container(border=True):
        if backend == "realtime_database":
            st.markdown("**Firebase Realtime Database** — synced to the cloud")
            st.caption("Chats follow your session id to any browser.")
        else:
            st.markdown("**This device** — local file")
            st.caption(detail)

    ui.eyebrow("Take it with you")
    payload = {
        chat_id: {
            "title": chat.get("title"),
            "pinned": bool(chat.get("pinned")),
            "messages": chat.get("messages", []),
        }
        for chat_id, chat in chats.items()
    }
    # Rendered unconditionally. Nesting a download button inside
    # ``if st.button(...)`` — as this page did — means the download vanishes on
    # the rerun the click triggers, so it can never actually be clicked.
    st.download_button(
        "Download all chats as JSON",
        data=json.dumps(payload, indent=2, ensure_ascii=False),
        file_name="omnix-chats.json",
        mime="application/json",
        icon=":material/download:",
        key="omnix-export-all",
    )
    st.caption(
        "Conversations opened this session include their messages; the rest "
        "export as titles only. Open a chat to pull its history down first."
    )

    ui.eyebrow("Start over")
    with st.container(border=True):
        st.markdown("**Delete every conversation**")
        st.caption("Removes them from storage as well. This can't be undone.")

        if st.session_state.get("_confirm_wipe"):
            with st.container(horizontal=True, gap="small"):
                if st.button("Delete them all", type="primary",
                             key="omnix-wipe-yes"):
                    for chat_id in list(get_chat_ids()):
                        delete_chat(chat_id)
                    if not st.session_state.get("chats"):
                        new_chat()
                    st.session_state.pop("_confirm_wipe", None)
                    st.toast("All conversations deleted",
                             icon=":material/delete_sweep:")
                    st.rerun()
                if st.button("Cancel", key="omnix-wipe-no"):
                    st.session_state.pop("_confirm_wipe", None)
                    st.rerun()
        elif st.button("Delete all conversations",
                       icon=":material/delete_sweep:", key="omnix-wipe"):
            st.session_state["_confirm_wipe"] = True
            st.rerun()

    with st.container(border=True):
        st.markdown("**Reset settings**")
        st.caption("Puts everything on this page back to its default.")
        st.button(
            "Reset to defaults",
            icon=":material/restart_alt:",
            key="omnix-reset",
            on_click=_reset_settings,
        )
