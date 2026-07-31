import streamlit as st
from conversation_manager import build_conversation
from chat_ui import show_chat_history, render_copy_button
from llm_manager import generate_response
from pdf_chat import process_pdf
from sidebar import show_sidebar
from vision_chat import process_image
from voice_chat import (
    speech_to_text,
    text_to_speech,
    play_audio
)
from web_search import build_web_query
from streaming import stream_response
from router import detect_task
from attachment_manager import (
    process_uploaded_file,
    read_code_file
)
from chat_manager import *
from database import (
    initialize_database,
    upgrade_database
)
from code_assistant import (
    detect_code_task,
    build_code_prompt
)
from project_analyzer import (
    extract_project,
    build_project_tree,
    read_project_files,
    build_project_review_prompt
)
from request_manager import build_query
from memory_manager import (
    get_memory,
    save_memory
)
from memory_extractor import extract_memory
from settings_page import show_settings_page
from workspaces import (
    render_workspace_selector,
    render_pdf_workspace,
    render_code_workspace,
    render_project_workspace,
    render_vision_workspace,
    render_web_workspace
)

st.set_page_config(
    page_title="Ominix",
    page_icon="🤖",
    layout="wide"
)
st.title("Ominix")
initialize_database()
upgrade_database()
initialize_chat()
provider, uploaded_file = show_sidebar(
    speech_to_text
)
attachments = process_uploaded_file(uploaded_file)

uploaded_pdf = attachments["pdf"]
uploaded_image = attachments["image"]
uploaded_code = attachments["code"]
uploaded_text = attachments["text"]
uploaded_project = attachments["project"]
# ==========================
# PDF Processing
# ==========================

if uploaded_pdf:

    if (
        "pdf_id" not in st.session_state
        or st.session_state.pdf_id
        != f"{uploaded_pdf.name}_{uploaded_pdf.size}"
    ):

        with st.spinner("Processing PDF..."):

            pdf_id, vector_store = process_pdf(
                uploaded_pdf
            )

            st.session_state.pdf_id = pdf_id

            if vector_store is not None:

                st.session_state.vector_store = vector_store

                st.sidebar.success(
                    "PDF loaded successfully!"
                )

            else:

                st.session_state.pop(
                    "vector_store",
                    None
                )

                st.sidebar.error(
                    "Could not extract text from this PDF."
                )

else:

    st.session_state.pop(
        "vector_store",
        None
    )

    st.session_state.pop(
        "pdf_id",
        None
    )

# Render Top Workspace Selector
render_workspace_selector()

ws_mode = st.session_state.get("workspace_mode", "chat")
chat_prompt = None

# Render Active Workspace / Settings / Chat
if st.session_state.get("show_settings", False):
    show_settings_page()
elif ws_mode == "pdf":
    render_pdf_workspace(uploaded_pdf, provider)
elif ws_mode == "code":
    render_code_workspace(uploaded_code, provider)
elif ws_mode == "project":
    render_project_workspace(uploaded_project, provider)
elif ws_mode == "vision":
    render_vision_workspace(uploaded_image, provider)
elif ws_mode == "web":
    render_web_workspace(provider)
else:
    # Initialize chat history
    show_chat_history(get_messages())

    # ==========================
    # Regenerate Response
    # ==========================
    if st.session_state.pop("regenerate_response", False):
        last_prompt = get_last_user_prompt()
        if last_prompt:
            with st.spinner(f"🟣 Omnix is regenerating ({provider})..."):
                result = generate_response(provider, last_prompt)
                new_answer = result["answer"]

            if new_answer:
                replace_last_assistant_message(new_answer)

            st.rerun()

    # Display attachment previews if files uploaded
    if uploaded_pdf or uploaded_image or uploaded_code or uploaded_text or uploaded_project:
        st.markdown('<div class="attachment-preview-container">', unsafe_allow_html=True)
        if uploaded_pdf:
            st.markdown(f'<div class="attachment-card">📄 <strong>{uploaded_pdf.name}</strong> <span class="attachment-size">({round(uploaded_pdf.size/1024, 1)} KB)</span></div>', unsafe_allow_html=True)
        if uploaded_image:
            st.markdown(f'<div class="attachment-card">🖼️ <strong>{uploaded_image.name}</strong></div>', unsafe_allow_html=True)
        if uploaded_code:
            st.markdown(f'<div class="attachment-card">💻 <strong>{uploaded_code.name}</strong></div>', unsafe_allow_html=True)
        if uploaded_text:
            st.markdown(f'<div class="attachment-card">📝 <strong>{uploaded_text.name}</strong></div>', unsafe_allow_html=True)
        if uploaded_project:
            st.markdown(f'<div class="attachment-card">📦 <strong>{uploaded_project.name}</strong></div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # React to user input
    chat_prompt = st.chat_input("Ask Omnix anything...")
if "voice_prompt" not in st.session_state:
    st.session_state.voice_prompt = ""
if "is_voice_input" not in st.session_state:
    st.session_state.is_voice_input = False

if "quick_action_prompt" in st.session_state and st.session_state.quick_action_prompt:
    prompt = st.session_state.pop("quick_action_prompt")
    st.session_state.is_voice_input = False
elif chat_prompt:
    prompt = chat_prompt
    st.session_state.is_voice_input = False
elif st.session_state.voice_prompt:
    prompt = st.session_state.voice_prompt
    st.session_state.voice_prompt = ""
    st.session_state.is_voice_input = True
else:
    prompt = None

if prompt:
    memories = extract_memory(prompt)

    if memories:
        for key, value in memories.items():
            save_memory(key, value)

        print("Saved memories:", memories)
        
    save_message("user", prompt)
    with st.chat_message("user", avatar="👤"):
        st.markdown(f'<div class="omnix-user-wrapper">{prompt}</div>', unsafe_allow_html=True)
        render_copy_button(prompt, key="copy_cur_user")

    # AI Planner
    tool = detect_task(prompt)
    # Uploaded files always take priority
    if uploaded_image:
        tool = "vision"
    elif uploaded_pdf:
        tool = "pdf"


    # ==========================
    # Build Query
    # ==========================

    # CODE ATTACHMENT
    if uploaded_code:
        with st.spinner("🟣 Omnix is analyzing code..."):
            query = build_query(
                prompt,
                tool,
                uploaded_pdf,
                uploaded_code,
                uploaded_project
            )

    # PROJECT ATTACHMENT
    elif uploaded_project:
        with st.spinner("🟣 Omnix is analyzing project..."):
            query = build_query(
                prompt,
                tool,
                uploaded_pdf,
                uploaded_code,
                uploaded_project
            )

    # PDF ATTACHMENT
    elif uploaded_pdf:
        with st.spinner("🟣 Omnix is searching PDF..."):
            query = build_query(
                prompt,
                tool,
                uploaded_pdf,
                uploaded_code,
                uploaded_project
            )

    # WEB SEARCH
    elif tool == "web":
        with st.spinner("🟣 Omnix is searching the web..."):
            query = build_query(
                prompt,
                tool,
                uploaded_pdf,
                uploaded_code,
                uploaded_project
            )

    # NORMAL CHAT
    else:
        query = prompt

    # ==========================
    # Generate Response
    # ==========================

    answer = None

    # IMAGE MODE
    if uploaded_image:
        with st.spinner("🖼️ Omnix is analyzing image..."):
            answer = process_image(
                uploaded_image,
                prompt
            )

    # TEXT MODE
    else:
        with st.spinner(f"🟣 Omnix is thinking ({provider})..."):
            conversation = build_conversation(
                get_messages()
            )

            memory = get_memory()

            memory_text = ""

            if memory:
                memory_text = "\n".join(
                    f"{key}: {value}"
                    for key, value in memory.items()
                )

            final_prompt = f"""
SYSTEM MEMORY

{memory_text}

----------------------

CONVERSATION

{conversation}

----------------------

CURRENT REQUEST

{query}
"""

            result = generate_response(
                provider,
                final_prompt
            )

            answer = result["answer"]

            if provider != "Auto" and result["provider"] != provider:
                st.warning(
                    f"⚠️ {provider} unavailable. Switched to {result['provider']}."
                )
            elif provider == "Auto":
                st.success(
                    f"🤖 Answered by {result['provider']}"
                )

    if not answer:
        answer = "I couldn't generate a response. Please try again."

    stream_response(answer)
    if st.session_state.is_voice_input:
        audio_file = text_to_speech(answer[:200])
        if audio_file:
            play_audio(audio_file)
        else:
            st.warning("🔊 Voice unavailable. ElevenLabs quota exceeded.")

    st.session_state.is_voice_input = False

    save_message("assistant", answer)