import streamlit as st
from chat_manager import (
    new_chat,
    switch_chat,
    rename_chat,
    pin_chat,
    delete_chat,
    search_chats
)


def inject_glassmorphism_css():
    st.markdown("""
    <style>
    /* =========================================================
       OMNIX SIDEBAR GLASSMORPHISM DESIGN SYSTEM
       ========================================================= */

    section[data-testid="stSidebar"] {
        background-color: #0B1120 !important;
        background-image: 
            radial-gradient(at 0% 0%, rgba(139, 92, 246, 0.12) 0px, transparent 50%),
            radial-gradient(at 100% 100%, rgba(99, 102, 241, 0.10) 0px, transparent 50%) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    }

    section[data-testid="stSidebar"] > div:first-child {
        background: rgba(17, 24, 39, 0.60) !important;
        backdrop-filter: blur(18px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(18px) saturate(180%) !important;
        padding: 1rem 0.85rem !important;
    }

    .omnix-glass-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 14px;
        margin-bottom: 12px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        backdrop-filter: blur(12px);
    }

    .omnix-logo-badge {
        width: 36px;
        height: 36px;
        border-radius: 12px;
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        box-shadow: 0 0 16px rgba(139, 92, 246, 0.45);
    }

    .omnix-brand-title {
        font-size: 17px;
        font-weight: 800;
        letter-spacing: -0.3px;
        color: #F8FAFC;
        background: linear-gradient(135deg, #FFFFFF 30%, #C4B5FD 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }

    .omnix-brand-subtitle {
        font-size: 10.5px;
        color: #94A3B8;
        font-weight: 500;
    }

    .new-chat-btn-container .stButton > button {
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%) !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border-radius: 14px !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        box-shadow: 0 6px 20px rgba(139, 92, 246, 0.35) !important;
        padding: 0.6rem 1rem !important;
        transition: all 0.25s ease-in-out !important;
    }

    .new-chat-btn-container .stButton > button:hover {
        transform: translateY(-2px) scale(1.01) !important;
        box-shadow: 0 8px 25px rgba(139, 92, 246, 0.5) !important;
    }

    .sidebar-section-title {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #94A3B8;
        margin: 12px 0 6px 4px;
    }

    .sidebar-divider {
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.08), transparent);
        margin: 10px 0;
    }

    div[data-baseweb="select"] > div {
        background: rgba(30, 41, 59, 0.5) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        color: #F8FAFC !important;
    }

    section[data-testid="stSidebar"] input {
        background: rgba(30, 41, 59, 0.5) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        color: #F8FAFC !important;
    }

    .chat-card-btn .stButton > button {
        text-align: left !important;
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.06) !important;
        border-radius: 12px !important;
        color: #CBD5E1 !important;
        padding: 0.5rem 0.75rem !important;
        font-size: 13px !important;
        transition: all 0.2s ease-in-out !important;
        width: 100% !important;
    }

    .chat-card-btn .stButton > button:hover {
        background: rgba(139, 92, 246, 0.15) !important;
        border-color: rgba(139, 92, 246, 0.4) !important;
        color: #FFFFFF !important;
        transform: translateX(2px) !important;
    }

    .active-chat-btn .stButton > button {
        background: linear-gradient(135deg, rgba(139, 92, 246, 0.25) 0%, rgba(99, 102, 241, 0.2) 100%) !important;
        border: 1px solid rgba(139, 92, 246, 0.5) !important;
        color: #F8FAFC !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 16px rgba(139, 92, 246, 0.25) !important;
    }

    .chat-menu-btn .stButton > button {
        background: transparent !important;
        border: none !important;
        color: #94A3B8 !important;
        padding: 0.4rem !important;
    }

    .glass-options-card {
        background: rgba(30, 41, 59, 0.7) !important;
        backdrop-filter: blur(16px) !important;
        border: 1px solid rgba(139, 92, 246, 0.3) !important;
        border-radius: 14px !important;
        padding: 10px 12px !important;
        margin: 8px 0 !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.3) !important;
    }

    .glass-options-card .stButton > button {
        background: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 10px !important;
        color: #F8FAFC !important;
        margin-bottom: 4px !important;
    }

    .omnix-badge {
        font-size: 11px;
        color: #8B5CF6;
        background: rgba(139, 92, 246, 0.12);
        padding: 4px 10px;
        border-radius: 20px;
        font-weight: 700;
        border: 1px solid rgba(139, 92, 246, 0.35);
        box-shadow: 0 0 10px rgba(139, 92, 246, 0.2);
    }
    </style>
    """, unsafe_allow_html=True)


def show_sidebar(speech_to_text):
    inject_glassmorphism_css()

    # 1. Brand Header with Settings icon in top-right
    col_brand, col_settings = st.sidebar.columns([5, 1])
    with col_brand:
        st.markdown("""
        <div class="omnix-glass-brand">
            <div class="omnix-logo-badge">🟣</div>
            <div>
                <div class="omnix-brand-title">Omnix</div>
                <div class="omnix-brand-subtitle">Your Intelligent AI Workspace</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col_settings:
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        if st.button("⚙️", key="sidebar_settings_btn", help="Settings"):
            st.session_state.show_settings = not st.session_state.get("show_settings", False)
            st.rerun()

    # 2. AI Model Selection
    st.sidebar.markdown('<div class="sidebar-section-title">⚡ AI Model</div>', unsafe_allow_html=True)
    provider = st.sidebar.selectbox(
        "🤖 Select AI Model",
        [
            "Auto",
            "Gemini",
            "Groq",
            "OpenRouter"
        ],
        label_visibility="collapsed"
    )

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # 3. Voice Input
    st.sidebar.markdown('<div class="sidebar-section-title">🎙 Voice Input</div>', unsafe_allow_html=True)
    if st.sidebar.button("🎤 Speak to Omnix", use_container_width=True):
        with st.spinner("🎤 Listening..."):
            voice_prompt = speech_to_text()

        st.toast(f"🎤 {voice_prompt}")

        if voice_prompt and voice_prompt.strip():
            st.session_state.voice_prompt = voice_prompt.strip()
            st.rerun()

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # 4. Universal Attachment
    st.sidebar.markdown('<div class="sidebar-section-title">📎 Attachments</div>', unsafe_allow_html=True)
    uploaded_file = st.sidebar.file_uploader(
        "📎 Add photos & files",
        type=[
            "pdf", "png", "jpg", "jpeg", "py", "java", "js", "ts",
            "c", "cpp", "h", "hpp", "html", "css", "sql", "json",
            "txt", "md", "zip"
        ],
        label_visibility="collapsed"
    )

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # 5. New Chat Button
    st.sidebar.markdown('<div class="new-chat-btn-container">', unsafe_allow_html=True)
    if st.sidebar.button("➕ New Chat", use_container_width=True):
        new_chat()
        st.rerun()
    st.sidebar.markdown('</div>', unsafe_allow_html=True)

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)

    # 6. Chat Search & List
    st.sidebar.markdown('<div class="sidebar-section-title">💬 Chats</div>', unsafe_allow_html=True)

    search_query = st.sidebar.text_input(
        "Search conversations...",
        key="search_input",
        placeholder="🔍 Search conversations...",
        label_visibility="collapsed"
    )

    for chat_id in search_chats(search_query):
        if chat_id not in st.session_state.chats:
            continue

        chat_data = st.session_state.chats[chat_id]
        title = chat_data.get("title", "Untitled Chat")
        if chat_data.get("pinned"):
            title = f"📌 {title}"

        is_active = (chat_id == st.session_state.get("current_chat"))
        if is_active:
            label = f"👉 {title}"
        else:
            label = f"💬 {title}"

        col1, col2 = st.sidebar.columns([5, 1])

        with col1:
            if is_active:
                st.markdown('<div class="active-chat-btn">', unsafe_allow_html=True)

            if st.button(
                label,
                key=f"chat_{chat_id}",
                use_container_width=True
            ):
                switch_chat(chat_id)
                st.rerun()

            if is_active:
                st.markdown('</div>', unsafe_allow_html=True)

        with col2:
            st.markdown('<div class="chat-menu-btn">', unsafe_allow_html=True)
            if st.button(
                "⋮",
                key=f"menu_{chat_id}"
            ):
                st.session_state.menu_chat = chat_id
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)
        # Show sub-menus immediately below the matching chat item
        if st.session_state.get("menu_chat") == chat_id:

            if "rename_chat" in st.session_state and st.session_state.rename_chat == chat_id:
                st.sidebar.markdown('<div class="glass-options-card">', unsafe_allow_html=True)
                st.sidebar.markdown('<div class="sidebar-section-title">✏️ Rename Chat</div>', unsafe_allow_html=True)
                new_title = st.sidebar.text_input(
                    "Rename Chat",
                    value=st.session_state.chats[chat_id].get("title", ""),
                    key="rename_input_val"
                )
                if st.sidebar.button("💾 Save", key=f"save_rename_{chat_id}"):
                    rename_chat(chat_id, new_title)
                    st.session_state.pop("rename_chat", None)
                    st.session_state.pop("menu_chat", None)
                    st.rerun()
                st.sidebar.markdown('</div>', unsafe_allow_html=True)

            elif "export_chat" in st.session_state and st.session_state.export_chat == chat_id:
                st.sidebar.markdown('<div class="glass-options-card">', unsafe_allow_html=True)
                st.sidebar.markdown('<div class="sidebar-section-title">📤 Export Chat</div>', unsafe_allow_html=True)
                from export_chat import export_txt, export_markdown, export_pdf
                txt = export_txt()
                st.sidebar.download_button("📝 Export TXT", data=txt, file_name="chat.txt", mime="text/plain", use_container_width=True, key=f"exp_txt_{chat_id}")
                md = export_markdown()
                st.sidebar.download_button("📘 Export Markdown", data=md, file_name="chat.md", mime="text/markdown", use_container_width=True, key=f"exp_md_{chat_id}")
                pdf_file = export_pdf()
                with open(pdf_file, "rb") as f:
                    st.sidebar.download_button("📄 Export PDF", data=f, file_name="chat.pdf", mime="application/pdf", use_container_width=True, key=f"exp_pdf_{chat_id}")
                if st.sidebar.button("⬅️ Back", key=f"back_exp_{chat_id}"):
                    st.session_state.pop("export_chat", None)
                    st.session_state.pop("menu_chat", None)
                    st.rerun()
                st.sidebar.markdown('</div>', unsafe_allow_html=True)

            elif "delete_chat" in st.session_state and st.session_state.delete_chat == chat_id:
                st.sidebar.markdown('<div class="glass-options-card">', unsafe_allow_html=True)
                st.sidebar.markdown('<div class="sidebar-section-title" style="color: #F87171;">⚠️ Delete Chat?</div>', unsafe_allow_html=True)
                st.sidebar.write("This action cannot be undone.")
                col_y, col_n = st.sidebar.columns(2)
                with col_y:
                    if st.button("✅ Yes", key=f"confirm_del_{chat_id}"):
                        delete_chat(chat_id)
                        st.session_state.pop("delete_chat", None)
                        st.session_state.pop("menu_chat", None)
                        st.rerun()
                with col_n:
                    if st.button("❌ No", key=f"cancel_del_{chat_id}"):
                        st.session_state.pop("delete_chat", None)
                        st.rerun()
                st.sidebar.markdown('</div>', unsafe_allow_html=True)

            else:
                st.sidebar.markdown('<div class="glass-options-card">', unsafe_allow_html=True)
                st.sidebar.markdown('<div class="sidebar-section-title">⚙️ Chat Options</div>', unsafe_allow_html=True)
                if st.sidebar.button("✏️ Rename", key=f"ren_{chat_id}"):
                    st.session_state.rename_chat = chat_id
                    st.rerun()
                pin_label = "📍 Unpin" if st.session_state.chats[chat_id].get("pinned") else "📌 Pin"
                if st.sidebar.button(pin_label, key=f"pin_{chat_id}"):
                    pin_chat(chat_id)
                    st.session_state.pop("menu_chat", None)
                    st.rerun()
                if st.sidebar.button("📤 Export", key=f"exp_{chat_id}"):
                    st.session_state.export_chat = chat_id
                    st.rerun()
                if st.sidebar.button("🗑️ Delete", key=f"del_{chat_id}"):
                    st.session_state.delete_chat = chat_id
                    st.rerun()
                st.sidebar.markdown('</div>', unsafe_allow_html=True)

    st.sidebar.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
    st.sidebar.markdown('<div class="omnix-badge" style="text-align: center; margin-top: 6px;">Omnix v1.0</div>', unsafe_allow_html=True)

    return provider, uploaded_file
