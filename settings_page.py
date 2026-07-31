import json
import streamlit as st
from memory_manager import get_memory, clear_memory, delete_memory_key
from chat_manager import delete_chat, get_chat_ids, new_chat


# ─────────────────────────────────────────────
#  Default settings values
# ─────────────────────────────────────────────
SETTING_DEFAULTS = {
    "set_user_name": "Omnix User",
    "set_def_model": "Auto",
    "set_temp": 0.7,
    "set_max_tokens": 2048,
    "set_streaming": True,
    "set_theme": "Dark (Default)",
    "set_accent": "Purple (#8B5CF6)",
    "set_font_size": "Medium (Default)",
    "set_chat_width": "Comfortable (Default)",
    "set_autoscroll": True,
    "set_timestamps": False,
    "set_avatars": True,
    "set_markdown": True,
    "set_code_highlight": True,
    "set_voice_in": True,
    "set_voice_out": True,
    "set_voice_speed": 1.0,
    "set_preview_files": True,
    "set_save_history": True,
}


def inject_settings_css():
    st.markdown("""
    <style>
    .settings-header-container {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 0 16px 0;
        margin-bottom: 16px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    .settings-title-group {
        display: flex;
        align-items: center;
        gap: 14px;
    }
    .settings-icon-badge {
        width: 46px;
        height: 46px;
        border-radius: 14px;
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 24px;
        box-shadow: 0 0 22px rgba(139, 92, 246, 0.45);
    }
    .settings-main-title {
        font-size: 26px;
        font-weight: 800;
        color: #F8FAFC;
        margin: 0;
        letter-spacing: -0.5px;
        background: linear-gradient(135deg, #FFFFFF 40%, #C4B5FD 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .settings-subtitle {
        font-size: 13px;
        color: #94A3B8;
        margin-top: 2px;
    }
    .settings-card {
        background: rgba(17, 24, 39, 0.55);
        backdrop-filter: blur(16px) saturate(180%);
        -webkit-backdrop-filter: blur(16px) saturate(180%);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 18px;
        padding: 20px 24px;
        margin-bottom: 20px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
        transition: all 0.25s ease-in-out;
    }
    .settings-card:hover {
        border-color: rgba(139, 92, 246, 0.3);
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
    }
    .settings-section-title {
        font-size: 16px;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 16px;
        display: flex;
        align-items: center;
        gap: 10px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        padding-bottom: 10px;
    }
    .profile-avatar {
        width: 52px;
        height: 52px;
        border-radius: 50%;
        background: linear-gradient(135deg, #8B5CF6, #6366F1);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 26px;
        box-shadow: 0 0 20px rgba(139, 92, 246, 0.4);
        border: 2px solid rgba(255, 255, 255, 0.2);
    }
    .settings-footer {
        text-align: center;
        padding: 20px 0;
        color: #94A3B8;
        font-size: 12px;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        margin-top: 30px;
    }
    </style>
    """, unsafe_allow_html=True)


def show_settings_page():
    inject_settings_css()

    # Header
    col_title, col_back = st.columns([5, 1])
    with col_title:
        st.markdown("""
        <div class="settings-header-container">
            <div class="settings-title-group">
                <div class="settings-icon-badge">⚙️</div>
                <div>
                    <div class="settings-main-title">Settings &amp; Preferences</div>
                    <div class="settings-subtitle">Customize your Omnix AI Workspace</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    with col_back:
        st.markdown("<div style='margin-top: 18px;'></div>", unsafe_allow_html=True)
        if st.button("⬅️ Back to Chat", key="back_to_chat", use_container_width=True):
            st.session_state.show_settings = False
            st.rerun()

    # Tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "👤 Profile & AI",
        "🎨 Appearance & Chat",
        "🧠 Memory & Voice",
        "📎 Attachments",
        "🔒 Privacy & Data",
    ])

    # ══ TAB 1: Profile & AI ══
    with tab1:
        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">👤 Profile</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1, 5])
        with c1:
            st.markdown("<div class='profile-avatar'>👤</div>", unsafe_allow_html=True)
        with c2:
            username = st.text_input("Username", value=st.session_state.get("set_user_name", "Omnix User"), key="set_user_name")
            st.text_input("Workspace Name", value="Omnix AI Workspace", key="set_ws_name", disabled=True)
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save Profile", key="save_profile_btn"):
            st.session_state["profile_username"] = username
            st.toast(f"✅ Profile saved — welcome, {username}!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">🤖 AI Settings</div>', unsafe_allow_html=True)
        col_a, col_b = st.columns(2)
        with col_a:
            models = ["Auto", "Gemini", "Groq", "OpenRouter"]
            cur_model = st.session_state.get("set_def_model", "Auto")
            st.selectbox("Default Model", models, index=models.index(cur_model) if cur_model in models else 0, key="set_def_model")
            st.slider("Temperature", 0.0, 1.0, value=float(st.session_state.get("set_temp", 0.7)), step=0.05, key="set_temp", help="Higher = more creative, Lower = more deterministic.")
        with col_b:
            st.slider("Max Response Length (tokens)", 256, 8192, value=int(st.session_state.get("set_max_tokens", 2048)), step=128, key="set_max_tokens")
            st.toggle("Enable Response Streaming", value=bool(st.session_state.get("set_streaming", True)), key="set_streaming")
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save AI Settings", key="save_ai_btn"):
            st.toast("✅ AI settings saved!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

    # ══ TAB 2: Appearance & Chat ══
    with tab2:
        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">🎨 Appearance</div>', unsafe_allow_html=True)
        c_app1, c_app2 = st.columns(2)
        with c_app1:
            st.selectbox("Theme", ["Dark (Default)", "Light (Coming Soon)"], index=0, key="set_theme", disabled=True)
            accents = ["Purple (#8B5CF6)", "Blue (#3B82F6)", "Green (#10B981)"]
            cur_accent = st.session_state.get("set_accent", "Purple (#8B5CF6)")
            st.selectbox("Accent Color", accents, index=accents.index(cur_accent) if cur_accent in accents else 0, key="set_accent")
        with c_app2:
            fonts = ["Small", "Medium (Default)", "Large"]
            cur_font = st.session_state.get("set_font_size", "Medium (Default)")
            st.selectbox("Font Size", fonts, index=fonts.index(cur_font) if cur_font in fonts else 1, key="set_font_size")
            widths = ["Compact", "Comfortable (Default)", "Wide"]
            cur_width = st.session_state.get("set_chat_width", "Comfortable (Default)")
            st.selectbox("Chat Width", widths, index=widths.index(cur_width) if cur_width in widths else 1, key="set_chat_width")
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save Appearance", key="save_appearance_btn"):
            st.toast("✅ Appearance settings saved!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">💬 Chat Preferences</div>', unsafe_allow_html=True)
        col_cp1, col_cp2 = st.columns(2)
        with col_cp1:
            st.toggle("Auto Scroll to Bottom", value=bool(st.session_state.get("set_autoscroll", True)), key="set_autoscroll")
            st.toggle("Show Timestamps", value=bool(st.session_state.get("set_timestamps", False)), key="set_timestamps")
            st.toggle("Display Avatars", value=bool(st.session_state.get("set_avatars", True)), key="set_avatars")
        with col_cp2:
            st.toggle("Enable Markdown Rendering", value=bool(st.session_state.get("set_markdown", True)), key="set_markdown")
            st.toggle("Enable Syntax Highlighting", value=bool(st.session_state.get("set_code_highlight", True)), key="set_code_highlight")
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save Chat Preferences", key="save_chat_prefs_btn"):
            st.toast("✅ Chat preferences saved!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

    # ══ TAB 3: Memory & Voice ══
    with tab3:
        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">🧠 Memory System</div>', unsafe_allow_html=True)
        mem = get_memory()
        mem_count = len(mem)
        m_col1, m_col2, m_col3 = st.columns([2, 1, 1])
        with m_col1:
            st.metric("Memory Status", "🟢 Active")
            st.metric("Stored Items", str(mem_count))
        with m_col2:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if st.button("🛠️ Manage Memory", key="manage_mem_btn", use_container_width=True):
                st.session_state["show_mem_dashboard"] = not st.session_state.get("show_mem_dashboard", False)
        with m_col3:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if st.button("🗑️ Clear All Memory", key="clear_all_mem_btn", use_container_width=True):
                clear_memory()
                st.session_state.pop("show_mem_dashboard", None)
                st.toast(f"🗑️ Cleared {mem_count} memory item(s).", icon="🗑️")
                st.rerun()

        if st.session_state.get("show_mem_dashboard", False):
            st.markdown("<hr style='border-color:rgba(255,255,255,0.06); margin: 16px 0;'>", unsafe_allow_html=True)
            if mem_count == 0:
                st.info("📭 No memory items stored yet.")
            else:
                st.markdown(f"**{mem_count} memory item(s)** — click 🗑️ to remove:")
                keys_to_delete = []
                for k, v in mem.items():
                    r1, r2, r3 = st.columns([2, 4, 1])
                    with r1:
                        st.markdown(f"**{k}**")
                    with r2:
                        st.markdown(v)
                    with r3:
                        if st.button("🗑️", key=f"del_mem_{k}", use_container_width=True):
                            keys_to_delete.append(k)
                for k in keys_to_delete:
                    delete_memory_key(k)
                if keys_to_delete:
                    st.toast(f"Removed: {', '.join(keys_to_delete)}", icon="🗑️")
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">🔊 Voice & Audio</div>', unsafe_allow_html=True)
        v_col1, v_col2 = st.columns(2)
        with v_col1:
            st.toggle("Enable Voice Input (Microphone)", value=bool(st.session_state.get("set_voice_in", True)), key="set_voice_in")
            st.toggle("Enable Voice Output (Speech)", value=bool(st.session_state.get("set_voice_out", True)), key="set_voice_out")
        with v_col2:
            st.slider("Speech Speed Multiplier", 0.5, 2.0, value=float(st.session_state.get("set_voice_speed", 1.0)), step=0.1, key="set_voice_speed")
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save Voice Settings", key="save_voice_btn"):
            st.toast("✅ Voice settings saved!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

    # ══ TAB 4: Attachments ══
    with tab4:
        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">📎 Attachments & File Handling</div>', unsafe_allow_html=True)
        att_col1, att_col2 = st.columns(2)
        with att_col1:
            st.text_input("Maximum Upload Size", value="50 MB", disabled=True, key="set_max_upload", help="Configured at the server level.")
            st.toggle("Preview Uploaded Files in Chat", value=bool(st.session_state.get("set_preview_files", True)), key="set_preview_files")
        with att_col2:
            st.text_area("Allowed File Types", value="PDF, PNG, JPG, JPEG, PY, JAVA, JS, TS, C, CPP, H, HPP, HTML, CSS, SQL, JSON, TXT, MD, ZIP", disabled=True, height=120, key="set_allowed_types")
        st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
        if st.button("💾 Save Attachment Settings", key="save_attach_btn"):
            st.toast("✅ Attachment settings saved!", icon="✅")
        st.markdown('</div>', unsafe_allow_html=True)

    # ══ TAB 5: Privacy & Data ══
    with tab5:
        st.markdown('<div class="settings-card">', unsafe_allow_html=True)
        st.markdown('<div class="settings-section-title">🔒 Privacy & Data Control</div>', unsafe_allow_html=True)

        st.toggle("Save Conversation History", value=bool(st.session_state.get("set_save_history", True)), key="set_save_history")
        st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

        # Four action buttons — all aligned in one row
        p_col1, p_col2, p_col3, p_col4 = st.columns(4)

        with p_col1:
            if st.button("📤 Export All Data", key="export_all_data_btn", use_container_width=True):
                chats = st.session_state.get("chats", {})
                export_payload = json.dumps(chats, indent=2, ensure_ascii=False)
                st.download_button(
                    label="⬇️ Download JSON",
                    data=export_payload,
                    file_name="omnix_chats_export.json",
                    mime="application/json",
                    key="download_export_btn",
                    use_container_width=True,
                )

        with p_col2:
            if st.button("🧹 Clear Memory", key="clear_mem_btn", use_container_width=True):
                count = len(get_memory())
                clear_memory()
                st.toast(f"🗑️ Cleared {count} memory item(s).", icon="🗑️")
                st.rerun()

        with p_col3:
            if st.button("🗑️ Delete All Chats", key="delete_all_chats_btn", use_container_width=True):
                chat_ids = get_chat_ids()
                if len(chat_ids) <= 1:
                    st.warning("⚠️ Only one chat exists. A new chat will be created first.")
                    new_chat()
                    chat_ids = get_chat_ids()
                deleted = 0
                for cid in list(chat_ids):
                    try:
                        delete_chat(cid)
                        deleted += 1
                    except Exception:
                        pass
                new_chat()
                st.toast(f"✅ Deleted {deleted} chat(s). Started fresh.", icon="✅")
                st.rerun()

        with p_col4:
            if st.button("🔄 Reset All Settings", key="reset_settings_btn", use_container_width=True):
                for key, default_val in SETTING_DEFAULTS.items():
                    st.session_state[key] = default_val
                st.toast("✅ All settings reset to defaults.", icon="✅")
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div class="settings-footer">
        Powered by <strong>Omnix AI</strong> &bull; Version 1.0
    </div>
    """, unsafe_allow_html=True)
