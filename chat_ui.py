import streamlit as st
import base64
import json
import streamlit.components.v1 as components



def render_copy_button(text, key=None, align="left"):
    if not text:
        return
    encoded_text = json.dumps(text)
    safe_key = (key or "btn").replace(" ", "_").replace("-", "_")
    justify = "flex-end" if align == "right" else "flex-start"
    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    html, body {{ width: 100%; height: 100%; background: transparent; overflow: hidden; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    .wrapper {{
        display: flex;
        justify-content: {justify};
        width: 100%;
        padding: 0 2px;
    }}
    .copy-btn {{
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 8px;
        color: #94A3B8;
        padding: 4px 10px;
        font-size: 11.5px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.2s ease;
        outline: none;
        white-space: nowrap;
    }}
    .copy-btn:hover {{
        background: rgba(139, 92, 246, 0.25);
        border-color: rgba(139, 92, 246, 0.5);
        color: #FFFFFF;
        box-shadow: 0 2px 10px rgba(139, 92, 246, 0.25);
    }}
    .copy-btn.copied {{
        background: rgba(34, 197, 94, 0.25) !important;
        border-color: rgba(34, 197, 94, 0.6) !important;
        color: #4ADE80 !important;
        box-shadow: 0 0 12px rgba(34, 197, 94, 0.3) !important;
    }}
    </style>
    </head>
    <body>
    <div class="wrapper">
      <button class="copy-btn" id="btn_{safe_key}" onclick="copyText()">📋 Copy</button>
    </div>
    <script>
    function copyText() {{
        var text = {encoded_text};
        var btn = document.getElementById("btn_{safe_key}");
        
        function markCopied() {{
            btn.innerText = "✓ Copied!";
            btn.classList.add("copied");
            setTimeout(function() {{
                btn.innerText = "📋 Copy";
                btn.classList.remove("copied");
            }}, 2000);
        }}
        
        function fallback() {{
            var t = document.createElement("textarea");
            t.value = text;
            t.style.position = "fixed";
            t.style.left = "-9999px";
            t.style.top = "-9999px";
            document.body.appendChild(t);
            t.focus();
            t.select();
            try {{
                document.execCommand("copy");
                markCopied();
            }} catch(e) {{
                console.error("Copy failed", e);
            }}
            document.body.removeChild(t);
        }}

        if (navigator.clipboard && window.isSecureContext) {{
            navigator.clipboard.writeText(text).then(markCopied).catch(fallback);
        }} else {{
            fallback();
        }}
    }}
    </script>
    </body>
    </html>
    """
    components.html(html_code, height=34)


def inject_main_chat_css():
    st.markdown("""
    <style>

    /* Copy Button Styling */
    .omnix-copy-btn-container {
        display: flex;
        align-items: center;
        margin-top: 6px;
        margin-bottom: 4px;
    }

    .omnix-copy-btn {
        display: inline-flex;
        align-items: center;
        gap: 5px;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 8px;
        color: #94A3B8;
        padding: 4px 10px;
        font-size: 11.5px;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.2s ease-in-out;
        user-select: none;
    }

    .omnix-copy-btn:hover {
        background: rgba(139, 92, 246, 0.25);
        border-color: rgba(139, 92, 246, 0.5);
        color: #FFFFFF;
        transform: translateY(-1px);
        box-shadow: 0 2px 10px rgba(139, 92, 246, 0.25);
    }

    .omnix-copy-btn.copied {
        background: rgba(34, 197, 94, 0.25) !important;
        border-color: rgba(34, 197, 94, 0.6) !important;
        color: #4ADE80 !important;
        box-shadow: 0 0 12px rgba(34, 197, 94, 0.3) !important;
    }

    /* =========================================================
       OMNIX MAIN CHAT & WELCOME SCREEN DESIGN SYSTEM
       ========================================================= */

    /* Main Container Layout */
    .main .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 6rem !important;
        max-width: 920px !important;
    }

    /* Main Title styling */
    .main h1 {
        font-size: 26px !important;
        font-weight: 800 !important;
        background: linear-gradient(135deg, #FFFFFF 40%, #C4B5FD 100%) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        margin-bottom: 1rem !important;
    }

    /* Chat Message Containers Base - Clean Normal Text View */
    [data-testid="stChatMessage"] {
        background: transparent !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border: none !important;
        border-radius: 0px !important;
        padding: 6px 10px !important;
        margin-bottom: 12px !important;
        box-shadow: none !important;
        width: 100% !important;
    }

    [data-testid="stChatMessage"]:hover {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    /* User Messages - Always Right Aligned */
    div[data-testid="stElementContainer"]:has(.omnix-user-wrapper),
    div[data-testid="stElementContainer"]:has([aria-label="Chat message avatar user"]) {
        display: flex !important;
        justify-content: flex-end !important;
        width: 100% !important;
    }

    div[data-testid="stChatMessage"]:has(.omnix-user-wrapper),
    div[data-testid="stChatMessage"]:has([aria-label="Chat message avatar user"]) {
        margin-left: auto !important;
        margin-right: 0 !important;
        max-width: 85% !important;
        flex-direction: row-reverse !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    /* Omnix Assistant Messages - Always Left Aligned */
    div[data-testid="stElementContainer"]:has(.omnix-assistant-wrapper),
    div[data-testid="stElementContainer"]:has([aria-label="Chat message avatar assistant"]),
    div[data-testid="stElementContainer"]:has([data-testid="stChatMessage"]):not(:has(.omnix-user-wrapper)):not(:has([aria-label="Chat message avatar user"])) {
        display: flex !important;
        justify-content: flex-start !important;
        width: 100% !important;
    }

    div[data-testid="stChatMessage"]:has(.omnix-assistant-wrapper),
    div[data-testid="stChatMessage"]:has([aria-label="Chat message avatar assistant"]),
    div[data-testid="stChatMessage"]:not(:has(.omnix-user-wrapper)):not(:has([aria-label="Chat message avatar user"])) {
        margin-right: auto !important;
        margin-left: 0 !important;
        max-width: 85% !important;
        flex-direction: row !important;
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
    }

    /* Avatars */
    [data-testid="stChatMessageAvatar"] {
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%) !important;
        border-radius: 12px !important;
        border: 1px solid rgba(255, 255, 255, 0.2) !important;
        box-shadow: 0 0 14px rgba(139, 92, 246, 0.4) !important;
    }

    /* Floating Chat Input Bar */
    div[data-testid="stChatInput"] {
        border-radius: 20px !important;
        background: rgba(17, 24, 39, 0.75) !important;
        backdrop-filter: blur(20px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.45) !important;
        padding: 4px 10px !important;
        transition: all 0.25s ease-in-out !important;
    }

    div[data-testid="stChatInput"]:focus-within {
        border-color: rgba(139, 92, 246, 0.7) !important;
        box-shadow: 0 12px 48px rgba(139, 92, 246, 0.35) !important;
    }

    div[data-testid="stChatInput"] textarea {
        color: #F8FAFC !important;
        font-size: 14px !important;
    }

    div[data-testid="stChatInput"] button {
        border-radius: 50% !important;
        background: linear-gradient(135deg, #8B5CF6, #6366F1) !important;
        border: none !important;
        color: white !important;
        box-shadow: 0 0 12px rgba(139, 92, 246, 0.5) !important;
    }

    div[data-testid="stChatInput"] button:hover {
        transform: scale(1.08) !important;
        box-shadow: 0 0 18px rgba(139, 92, 246, 0.8) !important;
    }

    /* Code Blocks Glass Styling */
    .stMarkdown pre {
        background: #0D1117 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        border-radius: 12px !important;
        padding: 12px !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.4) !important;
    }

    .stMarkdown code {
        color: #E2E8F0 !important;
        font-family: 'Fira Code', Consolas, monospace !important;
    }

    /* Tables */
    .stMarkdown table {
        width: 100% !important;
        border-collapse: collapse !important;
        margin: 12px 0 !important;
        border-radius: 12px !important;
        overflow: hidden !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
    }

    .stMarkdown th {
        background: rgba(139, 92, 246, 0.22) !important;
        color: #F8FAFC !important;
        padding: 8px 12px !important;
        font-weight: 600 !important;
    }

    .stMarkdown td {
        background: rgba(17, 24, 39, 0.45) !important;
        color: #CBD5E1 !important;
        padding: 8px 12px !important;
        border-top: 1px solid rgba(255, 255, 255, 0.05) !important;
    }

    /* Quotes */
    .stMarkdown blockquote {
        border-left: 3px solid #8B5CF6 !important;
        background: rgba(139, 92, 246, 0.08) !important;
        padding: 8px 14px !important;
        border-radius: 0 10px 10px 0 !important;
        color: #CBD5E1 !important;
    }

    /* Spinners */
    div[data-testid="stSpinner"] {
        background: rgba(17, 24, 39, 0.6) !important;
        backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(139, 92, 246, 0.35) !important;
        border-radius: 14px !important;
        padding: 8px 16px !important;
        box-shadow: 0 0 18px rgba(139, 92, 246, 0.25) !important;
    }

    /* =========================================================
       WELCOME SCREEN STYLES
       ========================================================= */
    .omnix-welcome-hero {
        text-align: center;
        padding: 20px 10px 10px 10px;
        margin-bottom: 20px;
    }

    .omnix-hero-badge {
        width: 64px;
        height: 64px;
        border-radius: 20px;
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
        display: inline-flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 0 35px rgba(139, 92, 246, 0.55);
        font-size: 32px;
        margin-bottom: 12px;
        animation: heroGlow 3s infinite ease-in-out;
    }

    @keyframes heroGlow {
        0%, 100% { box-shadow: 0 0 24px rgba(139, 92, 246, 0.45); transform: scale(1); }
        50% { box-shadow: 0 0 40px rgba(139, 92, 246, 0.8); transform: scale(1.04); }
    }

    .omnix-hero-title {
        font-size: 36px;
        font-weight: 800;
        color: #F8FAFC;
        letter-spacing: -0.8px;
        margin-bottom: 4px;
        background: linear-gradient(135deg, #FFFFFF 30%, #C4B5FD 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .omnix-hero-subtitle {
        font-size: 15px;
        font-weight: 600;
        color: #C4B5FD;
        margin-bottom: 8px;
    }

    .omnix-hero-desc {
        font-size: 13.5px;
        color: #94A3B8;
        max-width: 580px;
        margin: 0 auto 24px auto;
        line-height: 1.5;
    }

    .welcome-section-header {
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #8B5CF6;
        margin: 20px 0 12px 2px;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* Welcome Screen Glass Buttons */
    .welcome-card-btn .stButton > button {
        border-radius: 16px !important;
        background: rgba(17, 24, 39, 0.55) !important;
        backdrop-filter: blur(14px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(14px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #F8FAFC !important;
        padding: 0.75rem 0.85rem !important;
        height: 100% !important;
        min-height: 85px !important;
        text-align: left !important;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25) !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: center !important;
    }

    .welcome-card-btn .stButton > button:hover {
        background: rgba(139, 92, 246, 0.18) !important;
        border-color: rgba(139, 92, 246, 0.5) !important;
        color: #FFFFFF !important;
        box-shadow: 0 8px 26px rgba(139, 92, 246, 0.35) !important;
        transform: translateY(-2.5px) !important;
    }

    .suggested-prompt-btn .stButton > button {
        border-radius: 14px !important;
        background: rgba(30, 41, 59, 0.45) !important;
        backdrop-filter: blur(10px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #CBD5E1 !important;
        padding: 0.6rem 0.85rem !important;
        font-size: 13px !important;
        text-align: left !important;
        transition: all 0.25s ease-in-out !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.15) !important;
    }

    .suggested-prompt-btn .stButton > button:hover {
        background: rgba(139, 92, 246, 0.2) !important;
        border-color: rgba(139, 92, 246, 0.45) !important;
        color: #FFFFFF !important;
        box-shadow: 0 4px 18px rgba(139, 92, 246, 0.25) !important;
        transform: translateY(-1.5px) !important;
    }

    .welcome-footer-container {
        text-align: center;
        padding: 24px 0 10px 0;
        margin-top: 24px;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        color: #94A3B8;
        font-size: 12px;
        font-weight: 500;
    }

    /* Attachment Glass Badge Cards */
    .attachment-preview-container {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 12px;
    }

    .attachment-card {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(30, 41, 59, 0.55);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(139, 92, 246, 0.3);
        border-radius: 12px;
        padding: 6px 12px;
        font-size: 12.5px;
        color: #F8FAFC;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2);
    }

    .attachment-size {
        color: #94A3B8;
        font-size: 11px;
    }
    </style>
    """, unsafe_allow_html=True)


def render_welcome_screen():
    # Hero Section
    st.markdown("""
    <div class="omnix-welcome-hero">
        <div class="omnix-hero-badge">🟣</div>
        <div class="omnix-hero-title">Omnix</div>
        <div class="omnix-hero-subtitle">Your Intelligent AI Workspace</div>
        <div class="omnix-hero-desc">
            Ask questions, analyze files, generate code, explore ideas, and work with AI in one place.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------
    # Quick Action Cards Section (8 Cards Grid)
    # --------------------------------------------------
    st.markdown('<div class="welcome-section-header">⚡ Quick Actions</div>', unsafe_allow_html=True)

    quick_actions = [
        ("📄 Analyze PDF", "Extract insights & summarize documents", "Please summarize and analyze the uploaded PDF.", "qa_pdf"),
        ("🖼️ Analyze Image", "Vision analysis & image understanding", "Please analyze the uploaded image in detail.", "qa_img"),
        ("💻 Review Code", "Debug, refactor & optimize code", "Please review the code for improvements and bugs.", "qa_code"),
        ("📦 Analyze Project", "Explore project structure & files", "Please analyze the project structure and codebase.", "qa_proj"),
        ("🌐 Search the Web", "Real-time web search & facts", "Search the web for recent developments.", "qa_web"),
        ("🧠 Ask Anything", "Deep reasoning & general Q&A", "Explain how quantum computing works in simple terms.", "qa_ask"),
        ("🎤 Voice Assistant", "Hands-free voice recognition", "How can I use voice commands in Omnix?", "qa_voice"),
        ("📚 Summarize Doc", "Quick text & paper summary", "Summarize the key points of the document.", "qa_sum"),
    ]

    # Row 1
    r1_cols = st.columns(4)
    for idx in range(4):
        title, desc, prompt, key = quick_actions[idx]
        with r1_cols[idx]:
            st.markdown('<div class="welcome-card-btn">', unsafe_allow_html=True)
            if st.button(f"{title}\n\n{desc}", key=key, use_container_width=True):
                st.session_state.quick_action_prompt = prompt
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Row 2
    r2_cols = st.columns(4)
    for idx in range(4, 8):
        title, desc, prompt, key = quick_actions[idx]
        with r2_cols[idx - 4]:
            st.markdown('<div class="welcome-card-btn">', unsafe_allow_html=True)
            if st.button(f"{title}\n\n{desc}", key=key, use_container_width=True):
                st.session_state.quick_action_prompt = prompt
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

    # --------------------------------------------------
    # Suggested Prompts Section (8 Prompts Grid)
    # --------------------------------------------------
    st.markdown('<div class="welcome-section-header">💡 Try asking...</div>', unsafe_allow_html=True)

    suggested_prompts = [
        "Explain this Python code",
        "Summarize my PDF",
        "Review my project",
        "Generate a SQL query",
        "Find bugs in my code",
        "Explain machine learning",
        "Create a resume",
        "Search today's AI news"
    ]

    # Row 1 of Suggested Prompts
    p1_cols = st.columns(4)
    for idx in range(4):
        prompt_text = suggested_prompts[idx]
        with p1_cols[idx]:
            st.markdown('<div class="suggested-prompt-btn">', unsafe_allow_html=True)
            if st.button(f"✨ {prompt_text}", key=f"sp_{idx}", use_container_width=True):
                st.session_state.quick_action_prompt = prompt_text
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

    # Row 2 of Suggested Prompts
    p2_cols = st.columns(4)
    for idx in range(4, 8):
        prompt_text = suggested_prompts[idx]
        with p2_cols[idx - 4]:
            st.markdown('<div class="suggested-prompt-btn">', unsafe_allow_html=True)
            if st.button(f"✨ {prompt_text}", key=f"sp_{idx}", use_container_width=True):
                st.session_state.quick_action_prompt = prompt_text
                st.rerun()
            st.markdown('</div>', unsafe_allow_html=True)

    # Footer
    st.markdown("""
    <div class="welcome-footer-container">
        Powered by <strong>Omnix AI</strong> &bull; Version 1.0
    </div>
    """, unsafe_allow_html=True)


def show_chat_history(messages):
    inject_main_chat_css()

    if not messages:
        render_welcome_screen()
        return

    for index, message in enumerate(messages):
        if message["role"] == "user":
            with st.chat_message("user", avatar="👤"):
                st.markdown(f'<div class="omnix-user-wrapper">{message["content"]}</div>', unsafe_allow_html=True)
                render_copy_button(message["content"], key=f"copy_user_{index}", align="right")
        else:
            with st.chat_message("assistant", avatar="🟣"):
                st.markdown(f'<div class="omnix-assistant-wrapper">{message["content"]}</div>', unsafe_allow_html=True)
                render_copy_button(message["content"], key=f"copy_asst_{index}", align="left")

                # Show regenerate only for last assistant response
                if index == len(messages) - 1:
                    if st.button("🔄 Regenerate Response", key=f"regenerate_{index}"):
                        st.session_state.regenerate_response = True
                        st.rerun()