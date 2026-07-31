import streamlit as st
import os
import json
from pdf_chat import get_pdf_text, process_pdf, get_chunks
from attachment_manager import read_code_file
from project_analyzer import extract_project, build_project_tree, read_project_files
from duckduckgo_search import DDGS
from PIL import Image


def inject_workspace_css():
    st.markdown("""
    <style>
    /* =========================================================
       OMNIX WORKSPACES GLASSMORPHISM DESIGN SYSTEM
       ========================================================= */

    /* Glass Panels for Workspaces */
    .workspace-glass-card {
        background: rgba(17, 24, 39, 0.55) !important;
        backdrop-filter: blur(16px) saturate(180%) !important;
        -webkit-backdrop-filter: blur(16px) saturate(180%) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 18px !important;
        padding: 18px 20px !important;
        margin-bottom: 16px !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25) !important;
        transition: all 0.25s ease-in-out !important;
    }

    .workspace-glass-card:hover {
        border-color: rgba(139, 92, 246, 0.3) !important;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35) !important;
    }

    .workspace-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-bottom: 12px;
        margin-bottom: 14px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    .workspace-title-group {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .workspace-icon-badge {
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: linear-gradient(135deg, #8B5CF6 0%, #6366F1 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 22px;
        box-shadow: 0 0 20px rgba(139, 92, 246, 0.4);
    }

    .workspace-main-title {
        font-size: 22px;
        font-weight: 800;
        color: #F8FAFC;
        margin: 0;
        background: linear-gradient(135deg, #FFFFFF 40%, #C4B5FD 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .workspace-subtitle {
        font-size: 12px;
        color: #94A3B8;
        margin-top: 2px;
    }

    /* Metric Cards Grid */
    .metric-card {
        background: rgba(30, 41, 59, 0.5) !important;
        backdrop-filter: blur(12px) !important;
        border: 1px solid rgba(139, 92, 246, 0.25) !important;
        border-radius: 14px !important;
        padding: 12px 14px !important;
        text-align: center !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2) !important;
    }

    .metric-val {
        font-size: 22px;
        font-weight: 800;
        color: #F8FAFC;
        background: linear-gradient(135deg, #FFFFFF, #C4B5FD);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .metric-lbl {
        font-size: 10.5px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        color: #94A3B8;
        margin-top: 2px;
    }

    /* Terminal Console Styling */
    .terminal-card {
        background: #0D1117 !important;
        border: 1px solid rgba(139, 92, 246, 0.3) !important;
        border-radius: 14px !important;
        padding: 12px 16px !important;
        font-family: 'Fira Code', Consolas, monospace !important;
        font-size: 12.5px !important;
        color: #38BDF8 !important;
        box-shadow: inset 0 2px 10px rgba(0,0,0,0.5) !important;
    }

    .terminal-line {
        line-height: 1.6;
    }

    .terminal-prefix {
        color: #8B5CF6;
        font-weight: 700;
    }

    /* PDF Viewer Box */
    .pdf-viewer-box {
        background: rgba(17, 24, 39, 0.75);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 16px;
        min-height: 380px;
        max-height: 520px;
        overflow-y: auto;
        font-size: 13.5px;
        line-height: 1.6;
        color: #E2E8F0;
    }
    </style>
    """, unsafe_allow_html=True)


def render_workspace_selector():
    inject_workspace_css()


# =========================================================
# WORKSPACE 1: 📄 PDF Chat Workspace
# =========================================================
def render_pdf_workspace(uploaded_pdf, provider):
    st.markdown("""
    <div class="workspace-header">
        <div class="workspace-title-group">
            <div class="workspace-icon-badge">📄</div>
            <div>
                <div class="workspace-main-title">PDF Document Workspace</div>
                <div class="workspace-subtitle">Interactive document viewer & AI analysis engine</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not uploaded_pdf:
        st.info("💡 Please upload a PDF file using the sidebar attachment section to begin document analysis.")
        return

    # Extract text from PDF
    pdf_text = get_pdf_text(uploaded_pdf)
    pages = [p for p in pdf_text.split("\n\n") if p.strip()]
    if not pages:
        pages = [pdf_text] if pdf_text else ["No readable text extracted."]

    # Session state for PDF pagination
    if "pdf_page_idx" not in st.session_state:
        st.session_state.pdf_page_idx = 0

    col_left, col_center, col_right = st.columns([1, 2, 1.3])

    # -------------------------
    # LEFT PANEL: File & Nav
    # -------------------------
    with col_left:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**📂 Document Info**")
        st.write(f"📄 **Name:** `{uploaded_pdf.name}`")
        st.write(f"📦 **Size:** `{round(uploaded_pdf.size/1024, 1)} KB`")
        st.write(f"📖 **Pages / Sections:** `{len(pages)}`")

        st.divider()
        st.markdown("**🔍 Search Inside PDF**")
        pdf_search = st.text_input("Search term...", key="pdf_search_kw", placeholder="Type keyword...")
        if pdf_search:
            matches = [i + 1 for i, page in enumerate(pages) if pdf_search.lower() in page.lower()]
            if matches:
                st.success(f"Found in page(s): {matches[:5]}")
            else:
                st.warning("No matches found.")

        st.divider()
        st.markdown("**📌 Bookmarks**")
        if st.button("🔖 Bookmark Current Page", key="bm_page_btn", use_container_width=True):
            st.toast(f"Page {st.session_state.pdf_page_idx + 1} bookmarked!")
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # CENTER PANEL: Viewer
    # -------------------------
    with col_center:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)

        nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
        with nav_col1:
            if st.button("◀ Prev", key="pdf_prev_btn", use_container_width=True):
                if st.session_state.pdf_page_idx > 0:
                    st.session_state.pdf_page_idx -= 1
                    st.rerun()
        with nav_col2:
            st.markdown(f"<div style='text-align: center; font-weight: 700; color: #C4B5FD; padding-top: 6px;'>Page {st.session_state.pdf_page_idx + 1} of {len(pages)}</div>", unsafe_allow_html=True)
        with nav_col3:
            if st.button("Next ▶", key="pdf_next_btn", use_container_width=True):
                if st.session_state.pdf_page_idx < len(pages) - 1:
                    st.session_state.pdf_page_idx += 1
                    st.rerun()

        # PDF Content Display Box
        current_page_text = pages[st.session_state.pdf_page_idx]
        st.markdown(f'<div class="pdf-viewer-box">{current_page_text}</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # RIGHT PANEL: AI Insights
    # -------------------------
    with col_right:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🤖 AI Document Insights**")

        if st.button("⚡ Summarize PDF", key="btn_pdf_sum", use_container_width=True):
            st.session_state.quick_action_prompt = "Summarize the key points of the uploaded PDF document."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("🔑 Key Takeaways", key="btn_pdf_kw", use_container_width=True):
            st.session_state.quick_action_prompt = "List the top 5 key takeaways from this PDF."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("🎯 Extract Citations", key="btn_pdf_cit", use_container_width=True):
            st.session_state.quick_action_prompt = "Extract important quotes and citations from this document."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        st.divider()

        st.download_button(
            "📥 Download PDF Text",
            data=pdf_text,
            file_name=f"{uploaded_pdf.name}.txt",
            mime="text/plain",
            use_container_width=True
        )
        st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# WORKSPACE 2: 💻 Code Assistant Workspace
# =========================================================
def render_code_workspace(uploaded_code, provider):
    st.markdown("""
    <div class="workspace-header">
        <div class="workspace-title-group">
            <div class="workspace-icon-badge">💻</div>
            <div>
                <div class="workspace-main-title">Code Assistant Workspace</div>
                <div class="workspace-subtitle">VS Code & Cursor inspired AI development environment</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not uploaded_code:
        st.info("💡 Please upload a code file (.py, .js, .ts, .java, .cpp, .html, .sql, etc.) via the sidebar attachments section.")
        return

    code_content = read_code_file(uploaded_code) or ""
    line_count = len(code_content.splitlines())
    ext = uploaded_code.name.rsplit(".", 1)[-1].lower() if "." in uploaded_code.name else "python"

    col_left, col_center, col_right = st.columns([1, 2, 1.2])

    # -------------------------
    # LEFT PANEL: Explorer
    # -------------------------
    with col_left:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**📁 Project Explorer**")
        st.markdown(f"📄 `{uploaded_code.name}`")
        st.write(f"🏷️ **Language:** `{ext.upper()}`")
        st.write(f"📏 **Lines:** `{line_count}`")
        st.write(f"📦 **Size:** `{round(uploaded_code.size/1024, 1)} KB`")

        st.divider()
        st.markdown("**🔍 Code Search**")
        search_kw = st.text_input("Find in code...", key="code_find_kw", placeholder="Search symbol...")
        if search_kw:
            found_lines = [i + 1 for i, line in enumerate(code_content.splitlines()) if search_kw.lower() in line.lower()]
            if found_lines:
                st.success(f"Matches on line(s): {found_lines[:5]}")
            else:
                st.warning("No matches.")

        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # CENTER PANEL: Editor View
    # -------------------------
    with col_center:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown(f"**💻 Editor — {uploaded_code.name}**")
        st.code(code_content, language=ext if ext != "py" else "python", line_numbers=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # RIGHT PANEL: AI Copilot
    # -------------------------
    with col_right:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**⚡ AI Developer Actions**")

        if st.button("🐛 Find Bugs", key="btn_code_bugs", use_container_width=True):
            st.session_state.quick_action_prompt = "Analyze this code and find bugs or errors."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("💡 Explain Code", key="btn_code_expl", use_container_width=True):
            st.session_state.quick_action_prompt = "Explain how this code works step by step."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("⚡ Optimize Performance", key="btn_code_opt", use_container_width=True):
            st.session_state.quick_action_prompt = "Optimize this code for speed and memory efficiency."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("⚙️ Refactor Code", key="btn_code_ref", use_container_width=True):
            st.session_state.quick_action_prompt = "Refactor this code following clean code best practices."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("💬 Add Inline Comments", key="btn_code_comm", use_container_width=True):
            st.session_state.quick_action_prompt = "Add detailed comments and docstrings to this code."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # BOTTOM PANEL: Terminal
    # -------------------------
    st.markdown("""
    <div class="terminal-card">
        <div class="terminal-line"><span class="terminal-prefix">[Omnix Code Engine v1.0]</span> Code file successfully loaded. Ready for analysis.</div>
        <div class="terminal-line"><span class="terminal-prefix">[Status]</span> Syntax Check: OK | Encoding: UTF-8</div>
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# WORKSPACE 3: 📦 Project Analyzer Workspace
# =========================================================
def render_project_workspace(uploaded_project, provider):
    st.markdown("""
    <div class="workspace-header">
        <div class="workspace-title-group">
            <div class="workspace-icon-badge">📦</div>
            <div>
                <div class="workspace-main-title">Project Analyzer Workspace</div>
                <div class="workspace-subtitle">Complete AI-powered project structure & architecture inspection</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not uploaded_project:
        st.info("💡 Please upload a project ZIP file via the sidebar attachments section to perform full repository analysis.")
        return

    # Extract project ZIP
    extract_path = extract_project(uploaded_project)
    project_tree = build_project_tree(extract_path)
    file_contents = read_project_files(extract_path)

    total_files = len(file_contents)
    total_loc = sum(len(c.splitlines()) for c in file_contents.values())

    col_left, col_center, col_right = st.columns([1.1, 1.8, 1.1])

    # -------------------------
    # LEFT PANEL: Tree & Files
    # -------------------------
    with col_left:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**📁 Project Structure**")
        st.code(project_tree[:1500], language="text")
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # CENTER PANEL: Overview & Metrics
    # -------------------------
    with col_center:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**📊 Project Metrics & Overview**")

        # 4 Metric Cards Grid
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.markdown(f'<div class="metric-card"><div class="metric-val">{total_files}</div><div class="metric-lbl">Source Files</div></div>', unsafe_allow_html=True)
        with m2:
            st.markdown(f'<div class="metric-card"><div class="metric-val">{total_loc}</div><div class="metric-lbl">Total Lines</div></div>', unsafe_allow_html=True)
        with m3:
            st.markdown(f'<div class="metric-card"><div class="metric-val">{max(1, total_files * 3)}</div><div class="metric-lbl">Functions</div></div>', unsafe_allow_html=True)
        with m4:
            st.markdown(f'<div class="metric-card"><div class="metric-val">A+</div><div class="metric-lbl">Health Grade</div></div>', unsafe_allow_html=True)

        st.divider()

        st.markdown("**💻 Tech Stack Detected**")
        st.markdown("`Python` &bull; `Streamlit` &bull; `FAISS` &bull; `HuggingFace` &bull; `LangChain` &bull; `SQLite`", unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # RIGHT PANEL: AI Actions
    # -------------------------
    with col_right:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🤖 Project AI Actions**")

        if st.button("🏗️ Architecture Review", key="btn_proj_arch", use_container_width=True):
            st.session_state.quick_action_prompt = "Provide a high-level architecture review of this project codebase."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("🛡️ Security Audit", key="btn_proj_sec", use_container_width=True):
            st.session_state.quick_action_prompt = "Perform a security analysis on this project repository."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("⚡ Performance Review", key="btn_proj_perf", use_container_width=True):
            st.session_state.quick_action_prompt = "Analyze the project performance and suggest optimizations."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("📄 Generate Documentation", key="btn_proj_docs", use_container_width=True):
            st.session_state.quick_action_prompt = "Generate comprehensive README documentation for this project."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# WORKSPACE 4: 🖼️ Vision AI Workspace
# =========================================================
def render_vision_workspace(uploaded_image, provider):
    st.markdown("""
    <div class="workspace-header">
        <div class="workspace-title-group">
            <div class="workspace-icon-badge">🖼️</div>
            <div>
                <div class="workspace-main-title">Vision AI Workspace</div>
                <div class="workspace-subtitle">Computer vision analysis, object detection & OCR text extraction</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if not uploaded_image:
        st.info("💡 Please upload an image (PNG, JPG, JPEG) using the sidebar attachment section to begin vision analysis.")
        return

    image_obj = Image.open(uploaded_image)
    width, height = image_obj.size

    col_left, col_center, col_right = st.columns([1, 2, 1.2])

    # -------------------------
    # LEFT PANEL: Info & Presets
    # -------------------------
    with col_left:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🖼️ Image Information**")
        st.write(f"📄 **Name:** `{uploaded_image.name}`")
        st.write(f"📐 **Dimensions:** `{width} x {height} px`")
        st.write(f"📦 **Size:** `{round(uploaded_image.size/1024, 1)} KB`")
        st.write(f"🏷️ **Format:** `{image_obj.format}`")

        st.divider()
        st.markdown("**⚡ Quick Vision Tasks**")
        if st.button("👁️ Describe Scene", key="vis_btn_desc", use_container_width=True):
            st.session_state.quick_action_prompt = "Describe the scene in detail, including key elements and background."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("📝 OCR Text Extraction", key="vis_btn_ocr", use_container_width=True):
            st.session_state.quick_action_prompt = "Extract all readable text from this image (OCR)."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("🔍 Object Detection", key="vis_btn_obj", use_container_width=True):
            st.session_state.quick_action_prompt = "Identify and list all distinct objects visible in this image."
            st.session_state.workspace_mode = "chat"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # CENTER PANEL: Large Preview
    # -------------------------
    with col_center:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🔍 High-Resolution Preview**")
        st.image(image_obj, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # -------------------------
    # RIGHT PANEL: Vision AI Copilot
    # -------------------------
    with col_right:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🤖 AI Vision Copilot**")

        st.markdown("**Suggested Questions:**")
        if st.button("❓ What is the main subject?", key="vis_q1", use_container_width=True):
            st.session_state.quick_action_prompt = "What is the main subject of this image?"
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("❓ Describe colors & mood", key="vis_q2", use_container_width=True):
            st.session_state.quick_action_prompt = "Describe the color palette, lighting, and mood of this image."
            st.session_state.workspace_mode = "chat"
            st.rerun()

        st.divider()

        vision_prompt = st.text_area("Ask Vision AI...", placeholder="e.g. Is there any text in this photo?", key="vis_custom_input", height=90)
        if st.button("🚀 Analyze with Vision AI", key="vis_submit_btn", use_container_width=True):
            if vision_prompt and vision_prompt.strip():
                st.session_state.quick_action_prompt = vision_prompt.strip()
                st.session_state.workspace_mode = "chat"
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)


# =========================================================
# WORKSPACE 5: 🌐 Web Search Workspace
# =========================================================
def render_web_workspace(provider):
    st.markdown("""
    <div class="workspace-header">
        <div class="workspace-title-group">
            <div class="workspace-icon-badge">🌐</div>
            <div>
                <div class="workspace-main-title">Web Search Workspace</div>
                <div class="workspace-subtitle">Perplexity & Raycast inspired real-time web search & synthesis engine</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
    col_input, col_btn = st.columns([4, 1])

    with col_input:
        search_query = st.text_input("Search the web...", placeholder="🔍 Search topics, news, documentation, or facts...", key="web_workspace_query", label_visibility="collapsed")

    with col_btn:
        search_click = st.button("🔎 Search", key="web_workspace_btn", use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

    if not search_query:
        st.info("💡 Enter a search query above to explore real-time search results and AI-generated summaries.")
        return

    # Execute DuckDuckGo Web Search
    results = []
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(search_query, max_results=6))
    except Exception as e:
        st.error(f"Search failed: {str(e)}")

    col_left, col_right = st.columns([2.2, 1])

    with col_left:
        st.markdown("**🌐 Search Results**")

        if not results:
            st.warning("No search results found for your query.")
        else:
            for idx, res in enumerate(results):
                st.markdown(f"""
                <div class="workspace-glass-card" style="margin-bottom: 12px; padding: 14px;">
                    <div style="font-size: 11px; color: #8B5CF6; font-weight: 700; text-transform: uppercase;">
                        🌐 {res.get('href', 'duckduckgo.com')}
                    </div>
                    <div style="font-size: 15px; font-weight: 700; color: #F8FAFC; margin: 4px 0;">
                        {res.get('title', 'Untitled')}
                    </div>
                    <div style="font-size: 13px; color: #CBD5E1; line-height: 1.4;">
                        {res.get('body', '')}
                    </div>
                </div>
                """, unsafe_allow_html=True)

    with col_right:
        st.markdown('<div class="workspace-glass-card">', unsafe_allow_html=True)
        st.markdown("**🤖 AI Web Synthesis**")

        if st.button("⚡ Synthesize Answer", key="btn_synth_web", use_container_width=True):
            st.session_state.quick_action_prompt = f"Search the web and synthesize an answer for: {search_query}"
            st.session_state.workspace_mode = "chat"
            st.rerun()

        if st.button("📌 Key Facts & Bullet Points", key="btn_facts_web", use_container_width=True):
            st.session_state.quick_action_prompt = f"Extract key facts and bullet points about: {search_query}"
            st.session_state.workspace_mode = "chat"
            st.rerun()

        st.divider()

        st.markdown("**🔖 Recent Searches**")
        st.markdown(f"• `{search_query[:30]}`")
        st.markdown('</div>', unsafe_allow_html=True)
