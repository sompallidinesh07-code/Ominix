"""Omnix — a chat workspace that also reads documents, code, images, and the web.

This file is the request pipeline: collect input (typed, dictated, or a
suggestion chip), work out what the question is about, attach whatever context
is relevant, ask a provider, and render the answer.

Notable fixes from the previous version:

* The PDF index was rebuilt on every rerun. The guard compared a stored
  ``pdf_id`` against ``f"{name}_{size}"`` while ``process_pdf`` returned a
  content hash, so the two never matched and every keystroke re-embedded the
  whole document. Uploads are now tracked by an explicit signature.
* Regenerating an answer bypassed memory and conversation history, so the
  retried answer was built from a different prompt than the original. Both
  paths now go through ``_compose``.
* Optional providers are imported at the point of use. A missing Pillow or
  elevenlabs install used to take down the entire app at startup.
"""

import streamlit as st

from ui import ui
from features.attachment_manager import process_uploaded_file
from chat.chat_manager import (
    get_last_user_prompt,
    get_messages,
    initialize_chat,
    replace_last_assistant_message,
    save_message,
)
from ui.chat_ui import render_attachment_bar, show_chat_history
from chat.conversation_manager import build_conversation
from auth import show_login_gate
from core.llm_manager import generate_response
from chat.memory_extractor import extract_memory
from chat.memory_manager import get_memory, save_memory
from features.pdf_chat import pdf_error, process_pdf
from core.request_manager import build_query
from core.router import detect_task
from ui.settings_page import seed_settings, setting, show_settings_page
from ui.sidebar import show_sidebar
from core.streaming import stream_response
from ui.workspaces import (
    render_code_workspace,
    render_pdf_workspace,
    render_project_workspace,
    render_vision_workspace,
    render_web_workspace,
    render_workspace_selector,
)

st.set_page_config(
    page_title="Omnix",
    page_icon="🟣",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─────────────────────────────────────────────────────────────
#  Attachments
# ─────────────────────────────────────────────────────────────

def _index_pdf(uploaded_pdf) -> None:
    """Build the retrieval index once per uploaded file.

    The signature is the file's name and size — cheap to compute on every run,
    unlike hashing the bytes, and enough to notice a different upload.
    """
    if uploaded_pdf is None:
        for key in ("vector_store", "pdf_id", "pdf_sig"):
            st.session_state.pop(key, None)
        return

    signature = f"{uploaded_pdf.name}:{uploaded_pdf.size}"
    if st.session_state.get("pdf_sig") == signature:
        return

    with st.spinner("Reading the document…"):
        pdf_id, vector_store = process_pdf(uploaded_pdf)

    st.session_state.pdf_sig = signature
    st.session_state.pdf_id = pdf_id

    if vector_store is not None:
        st.session_state.vector_store = vector_store
        st.toast(f"{uploaded_pdf.name} is ready", icon=":material/task_alt:")
    else:
        st.session_state.pop("vector_store", None)
        st.toast(
            pdf_error() or "Couldn't read that PDF.",
            icon=":material/error:",
        )


# ─────────────────────────────────────────────────────────────
#  Prompt assembly
# ─────────────────────────────────────────────────────────────

def _compose(query: str) -> str:
    """Wrap a request in remembered facts and the conversation so far."""
    memory = get_memory() or {}
    memory_text = "\n".join(f"{key}: {value}" for key, value in memory.items())
    conversation = build_conversation(get_messages())

    sections = []
    if memory_text:
        sections.append(f"WHAT YOU KNOW ABOUT THE USER\n\n{memory_text}")
    if conversation:
        sections.append(f"CONVERSATION SO FAR\n\n{conversation}")
    sections.append(f"CURRENT REQUEST\n\n{query}")

    return "\n\n---\n\n".join(sections)


def _ask(provider: str, prompt: str) -> dict:
    """Send a composed prompt, honouring the generation settings."""
    return generate_response(
        provider,
        prompt,
        temperature=float(setting("set_temp")),
        max_tokens=int(setting("set_max_tokens")),
    )


def _remember(prompt: str) -> None:
    facts = extract_memory(prompt)
    if not facts:
        return
    for key, value in facts.items():
        save_memory(key, value)
    st.toast(
        "Noted: " + ", ".join(facts),
        icon=":material/psychology:",
    )


# ─────────────────────────────────────────────────────────────
#  Page
# ─────────────────────────────────────────────────────────────

if not show_login_gate():
    st.stop()

seed_settings()
initialize_chat()

provider, uploaded_file = show_sidebar()

attachments = process_uploaded_file(uploaded_file)
uploaded_pdf = attachments["pdf"]
uploaded_image = attachments["image"]
uploaded_code = attachments["code"]
uploaded_text = attachments["text"]
uploaded_project = attachments["project"]

_index_pdf(uploaded_pdf)

in_settings = bool(st.session_state.get("show_settings", False))
mode = st.session_state.get("workspace_mode", "chat")

# Conversation reads better with a capped measure; workspaces need the full
# width for their side-by-side layouts.
ui.apply_chrome(narrow=(mode == "chat" and not in_settings))

if in_settings:
    show_settings_page()
    st.stop()

mode = render_workspace_selector()

if mode == "pdf":
    render_pdf_workspace(uploaded_pdf, provider)
    st.stop()
if mode == "code":
    render_code_workspace(uploaded_code, provider)
    st.stop()
if mode == "project":
    render_project_workspace(uploaded_project, provider)
    st.stop()
if mode == "vision":
    render_vision_workspace(uploaded_image, provider)
    st.stop()
if mode == "web":
    render_web_workspace(provider)
    st.stop()


# ─────────────────────────────────────────────────────────────
#  Conversation
# ─────────────────────────────────────────────────────────────

# Asked for before the history is drawn, though it renders pinned to the
# bottom of the page either way. Reading it first means a new message can be
# appended before the transcript renders — which is what keeps the welcome
# screen from sitting above the first exchange.
chat_prompt = st.chat_input("Ask anything, or ask about an attachment")

spoken = False
prompt = None

if st.session_state.get("quick_action_prompt"):
    prompt = st.session_state.pop("quick_action_prompt")
elif chat_prompt:
    prompt = chat_prompt
elif st.session_state.get("voice_prompt"):
    prompt = st.session_state.pop("voice_prompt")
    spoken = True

if prompt:
    _remember(prompt)
    save_message("user", prompt)

show_chat_history(get_messages())

if st.session_state.pop("regenerate_response", False):
    last_prompt = get_last_user_prompt()
    if last_prompt:
        with st.spinner("Trying a different answer…"):
            result = _ask(provider, _compose(last_prompt))
        if result["provider"] == "None":
            # Never overwrite a real answer with a provider error.
            st.error(result["answer"])
        else:
            replace_last_assistant_message(result["answer"])
            st.rerun()

if setting("set_preview_files"):
    render_attachment_bar(attachments)


# ─────────────────────────────────────────────────────────────
#  Answer it
# ─────────────────────────────────────────────────────────────

if prompt:
    has_pdf = uploaded_pdf is not None
    has_image = uploaded_image is not None
    tool = detect_task(prompt, has_pdf=has_pdf, has_image=has_image)

    answer = None
    failed = False

    if has_image:
        with st.spinner("Looking at the image…"):
            from features.vision_chat import process_image

            answer = process_image(uploaded_image, prompt)
    else:
        # Attachments outrank the router: if a file is in hand, the question is
        # almost certainly about it.
        label = (
            "code" if uploaded_code
            else "project" if uploaded_project
            else "pdf" if uploaded_pdf
            else "text" if uploaded_text
            else "web" if tool == "web"
            else ""
        )
        if label:
            spinner_text = {
                "code": "Reading the code…",
                "project": "Walking the project…",
                "pdf": "Searching the document…",
                "text": "Reading the file…",
                "web": "Searching the web…",
            }
            with st.spinner(spinner_text[label]):
                query = build_query(
                    prompt,
                    tool,
                    uploaded_pdf,
                    uploaded_code,
                    uploaded_project,
                    uploaded_text,
                )
        else:
            query = prompt

        with st.spinner("Thinking…"):
            result = _ask(provider, _compose(query))
            answer = result["answer"]

        if result["provider"] == "None":
            failed = True
            st.error(answer)
        elif provider != "Auto" and result["provider"] != provider:
            st.caption(
                f":material/swap_horiz: {provider} didn't answer — "
                f"{result['provider']} did."
            )
        elif provider == "Auto":
            st.caption(f":material/check: Answered by {result['provider']}")

    if failed:
        # A provider refusal describes this request, not the conversation.
        # Saving it as an assistant turn fed the error text back to the model as
        # context on every later message, so the app kept apologising for a
        # problem that had already passed.
        st.stop()

    if not answer:
        answer = "I couldn't put an answer together. Try rephrasing the question."

    stream_response(answer)
    save_message("assistant", answer)

    if spoken and setting("set_voice_out"):
        try:
            from features.voice_chat import last_error, play_audio, text_to_speech

            audio = text_to_speech(answer[:400])
            if audio:
                play_audio(audio)
            else:
                st.caption(f":material/volume_off: No spoken reply — {last_error()}")
        except ImportError:
            st.caption(":material/volume_off: Spoken replies need `pip install elevenlabs`.")
