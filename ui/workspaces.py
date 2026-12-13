"""The five workspaces and the switcher that reaches them.

``render_workspace_selector`` used to be an empty function that only injected
CSS, so ``workspace_mode`` was never set and none of the five panels below
could be opened. That is fixed here with a segmented control across the top.

Layout is native throughout. The previous version wrapped panels in
``st.markdown('<div class="workspace-glass-card">')`` and closed them with a
second ``st.markdown``, which does not work: Streamlit renders each element
into its own container, so the div wrapped nothing and the card styling never
applied. ``st.container(border=True)`` does what those wrappers were reaching
for, and it is themed from config.toml.
"""

from __future__ import annotations

import streamlit as st

from ui import ui
from features.attachment_manager import read_code_file
from features.pdf_chat import get_pdf_pages, get_pdf_text, pdf_error
from features.project_analyzer import (
    build_project_tree,
    extract_project,
    read_project_files,
    summarize_project,
)
from features.web_search import search_error, search_results

# label → (mode key, Material Symbol)
WORKSPACES = {
    "Chat": ("chat", "forum"),
    "PDF": ("pdf", "description"),
    "Code": ("code", "code"),
    "Project": ("project", "folder_zip"),
    "Vision": ("vision", "image"),
    "Web": ("web", "travel_explore"),
}

_MODE_TO_LABEL = {mode: label for label, (mode, _) in WORKSPACES.items()}

# Syntax highlighting hints for extensions whose name differs from the language.
_LANGUAGE_ALIASES = {
    "py": "python", "js": "javascript", "ts": "typescript",
    "jsx": "javascript", "tsx": "typescript", "yml": "yaml",
    "sh": "bash", "rb": "ruby", "rs": "rust", "kt": "kotlin",
    "cc": "cpp", "cxx": "cpp", "h": "cpp", "hpp": "cpp",
    "md": "markdown", "txt": "text",
}


# ─────────────────────────────────────────────────────────────
#  Switcher
# ─────────────────────────────────────────────────────────────

def _on_workspace_pick() -> None:
    """Mirror a user's click into ``workspace_mode``.

    Runs before the script body, which keeps one rule true: ``workspace_mode``
    is the single source of truth, and the widget is reconciled to it below.
    Without that, a workspace button that sends the user to the conversation
    would be overruled by the still-selected pill and bounce straight back.
    """
    label = st.session_state.get("omnix_workspace_pick")
    if label in WORKSPACES:
        st.session_state.workspace_mode = WORKSPACES[label][0]
        st.session_state.show_settings = False


def render_workspace_selector() -> str:
    """Draw the workspace bar and return the active mode."""
    mode = st.session_state.get("workspace_mode", "chat")
    label = _MODE_TO_LABEL.get(mode, "Chat")

    # Seed the widget before it is instantiated — the only point at which a
    # widget's state may be written. On a click run the callback above has
    # already aligned the two, so this never overwrites a user's choice.
    if st.session_state.get("omnix_workspace_pick") != label:
        st.session_state["omnix_workspace_pick"] = label

    st.space("small")
    with st.container(key="omnix-nav"):
        st.segmented_control(
            "Workspace",
            options=list(WORKSPACES),
            selection_mode="single",
            format_func=lambda name: f":material/{WORKSPACES[name][1]}: {name}",
            label_visibility="collapsed",
            key="omnix_workspace_pick",
            on_change=_on_workspace_pick,
        )
    st.space("small")

    return st.session_state.get("workspace_mode", "chat")


def _to_chat(prompt: str) -> None:
    """Queue a prompt and hand off to the conversation view."""
    st.session_state.quick_action_prompt = prompt
    st.session_state.workspace_mode = "chat"
    st.rerun()


def _action_button(label: str, icon: str, prompt: str, key: str) -> None:
    if st.button(label, icon=f":material/{icon}:", key=key, width="stretch"):
        _to_chat(prompt)


# ─────────────────────────────────────────────────────────────
#  1. PDF
# ─────────────────────────────────────────────────────────────

def render_pdf_workspace(uploaded_pdf, provider) -> None:
    ui.page_header(
        "description", "PDF workspace", "Read a document and question it"
    )

    if not uploaded_pdf:
        ui.empty_state(
            "upload_file",
            "No document loaded",
            "Attach a PDF from the sidebar to read it here and ask questions "
            "about its contents.",
        )
        return

    pages = get_pdf_pages(uploaded_pdf)
    if not pages:
        st.warning(
            pdf_error() or "No readable text could be extracted from this PDF."
        )
        return

    total = len(pages)

    # The slider's own key is the page number, so there is exactly one place
    # the current page lives. Clamp it here, before the widget exists — a
    # smaller document replacing a larger one would otherwise leave a stored
    # page number out of range, which the slider rejects.
    stored = st.session_state.get("pdf_page", 1)
    st.session_state["pdf_page"] = min(max(1, int(stored)), total)

    left, centre, right = st.columns([1, 2, 1.2], gap="medium")

    with left:
        ui.eyebrow("Document")
        with st.container(border=True):
            st.markdown(f"**{uploaded_pdf.name}**")
            st.caption(
                f"{_kb(uploaded_pdf.size)} · "
                f"{total} page{'s' if total != 1 else ''}"
            )

        ui.eyebrow("Find")
        term = st.text_input(
            "Search inside the document",
            key="pdf_search_kw",
            placeholder="Search term",
            label_visibility="collapsed",
        )
        if term:
            hits = [
                i + 1 for i, page in enumerate(pages) if term.lower() in page.lower()
            ]
            if hits:
                st.caption(f"Found on {len(hits)} page(s): {_page_list(hits)}")
                # Jumping to the first hit is the reason anyone searches a
                # document; reporting the count alone leaves the work undone.
                # Safe to write pdf_page here — the slider comes later.
                if st.button(
                    f"Go to page {hits[0]}",
                    icon=":material/arrow_forward:",
                    key="pdf_jump",
                    width="stretch",
                ):
                    st.session_state["pdf_page"] = hits[0]
                    st.rerun()
            else:
                st.caption("No matches.")

    with centre:
        if total > 1:
            st.slider(
                "Page",
                min_value=1,
                max_value=total,
                key="pdf_page",
                label_visibility="collapsed",
            )
        page_number = st.session_state["pdf_page"]
        ui.eyebrow(f"Page {page_number} of {total}")

        body = pages[page_number - 1]
        ui.reader(body or "This page contains no extractable text.")

    with right:
        ui.eyebrow("Ask about this")
        _action_button(
            "Summarise", "summarize", "Summarise the key points of the "
            "uploaded PDF document.", "btn_pdf_sum",
        )
        _action_button(
            "Key takeaways", "key", "List the most important takeaways from "
            "this PDF, with the page each one came from.", "btn_pdf_kw",
        )
        _action_button(
            "Find the claims", "format_quote", "Extract the main claims and "
            "any quotes or citations from this document.", "btn_pdf_cit",
        )

        ui.eyebrow("Export")
        st.download_button(
            "Download text",
            data=get_pdf_text(uploaded_pdf),
            file_name=f"{uploaded_pdf.name.rsplit('.', 1)[0]}.txt",
            mime="text/plain",
            icon=":material/download:",
            width="stretch",
        )


# ─────────────────────────────────────────────────────────────
#  2. Code
# ─────────────────────────────────────────────────────────────

def render_code_workspace(uploaded_code, provider) -> None:
    ui.page_header("code", "Code workspace", "Read a file and ask about it")

    if not uploaded_code:
        ui.empty_state(
            "upload_file",
            "No file loaded",
            "Attach a source file from the sidebar — Python, JavaScript, Java, "
            "C++, SQL, HTML and similar are all read as text.",
        )
        return

    content = read_code_file(uploaded_code) or ""
    if not content.strip():
        st.warning("This file appears to be empty or is not readable as text.")
        return

    lines = content.splitlines()
    extension = (
        uploaded_code.name.rsplit(".", 1)[-1].lower()
        if "." in uploaded_code.name
        else ""
    )
    language = _LANGUAGE_ALIASES.get(extension, extension or "text")

    left, centre, right = st.columns([1, 2, 1.2], gap="medium")

    with left:
        ui.eyebrow("File")
        with st.container(border=True):
            st.markdown(f"**{uploaded_code.name}**")
            st.caption(
                f"{language} · {len(lines)} lines · {_kb(uploaded_code.size)}"
            )

        ui.eyebrow("Find")
        term = st.text_input(
            "Search in file",
            key="code_find_kw",
            placeholder="Symbol or text",
            label_visibility="collapsed",
        )
        if term:
            hits = [
                (i + 1, line.strip())
                for i, line in enumerate(lines)
                if term.lower() in line.lower()
            ]
            if hits:
                st.caption(f"{len(hits)} match(es)")
                # Showing the matching line, not just its number, is what
                # makes a search result useful without scrolling to it.
                for number, text in hits[:8]:
                    st.code(f"{number}: {text[:70]}", language=None)
            else:
                st.caption("No matches.")

    with centre:
        ui.eyebrow("Source")
        st.code(content, language=language, line_numbers=True, height=520)

    with right:
        ui.eyebrow("Ask about this")
        _action_button(
            "Explain it", "lightbulb",
            "Explain how this code works, step by step.", "btn_code_expl",
        )
        _action_button(
            "Find bugs", "bug_report",
            "Review this code for bugs, edge cases and likely runtime errors.",
            "btn_code_bugs",
        )
        _action_button(
            "Refactor", "auto_fix_high",
            "Refactor this code for clarity, and explain each change.",
            "btn_code_ref",
        )
        _action_button(
            "Speed it up", "speed",
            "Find the performance bottlenecks in this code and suggest fixes.",
            "btn_code_opt",
        )
        _action_button(
            "Document it", "comment",
            "Add docstrings and comments to this code, explaining why rather "
            "than what.", "btn_code_comm",
        )


# ─────────────────────────────────────────────────────────────
#  3. Project
# ─────────────────────────────────────────────────────────────

def render_project_workspace(uploaded_project, provider) -> None:
    ui.page_header(
        "folder_zip", "Project workspace", "Inspect a whole codebase at once"
    )

    if not uploaded_project:
        ui.empty_state(
            "folder_zip",
            "No project loaded",
            "Attach a .zip of your project from the sidebar to see its "
            "structure and ask about the codebase as a whole.",
        )
        return

    try:
        with st.spinner("Reading the archive…"):
            extract_path = extract_project(uploaded_project)
            tree = build_project_tree(extract_path)
            stats = summarize_project(extract_path)
    except Exception as exc:
        st.error(f"Could not read this archive: {exc}")
        return

    if not stats["files"]:
        st.warning(
            "No source files found in the archive. Check that the zip contains "
            "the project itself rather than a single nested folder of binaries."
        )
        return

    ui.eyebrow("Measured")
    figures = st.columns(4)
    # Every figure below is counted from the files. The previous version
    # multiplied the file count by three to invent a function total and
    # printed a fixed "A+" grade.
    with figures[0]:
        ui.stat(f"{stats['files']:,}", "Source files")
    with figures[1]:
        ui.stat(f"{stats['lines']:,}", "Lines")
    with figures[2]:
        ui.stat(f"{stats['definitions']:,}", "Definitions")
    with figures[3]:
        ui.stat(f"{stats['avg_file_lines']:,}", "Avg lines/file")

    st.space("small")
    left, right = st.columns([1.6, 1], gap="medium")

    with left:
        ui.eyebrow("Structure")
        ui.reader(tree or "Empty archive.")

    with right:
        ui.eyebrow("Composition")
        with st.container(border=True):
            for name, count in stats["languages"].most_common(6):
                bar_left, bar_right = st.columns([1, 2], vertical_alignment="center")
                with bar_left:
                    st.caption(name)
                with bar_right:
                    st.progress(
                        count / stats["files"],
                        text=f"{count:,} files ({count / stats['files']:.0%})",
                    )

        if stats["stack"]:
            ui.eyebrow("Detected")
            with st.container(horizontal=True, gap="small"):
                for item in stats["stack"][:8]:
                    st.badge(item, color="violet")

        if stats["largest"][0]:
            ui.eyebrow("Largest file")
            st.caption(f"{stats['largest'][0]} — {stats['largest'][1]:,} lines")

        ui.eyebrow("Ask about this")
        _action_button(
            "Architecture review", "architecture",
            "Review the architecture of this project: how it is organised, "
            "where the seams are, and what you would change.", "btn_proj_arch",
        )
        _action_button(
            "Security review", "shield",
            "Review this project for security problems, including secrets in "
            "source, injection risks and unsafe defaults.", "btn_proj_sec",
        )
        _action_button(
            "Write a README", "description",
            "Write a README for this project: what it does, how to run it, "
            "and how the pieces fit together.", "btn_proj_docs",
        )

    # Loaded lazily: the file bodies are only needed if the user asks for them.
    with st.expander("File contents sent to the model"):
        contents = read_project_files(extract_path)
        st.caption(f"{len(contents):,} characters across {stats['files']} files")
        st.code(contents[:20000] or "No readable files.", language=None, height=300)


# ─────────────────────────────────────────────────────────────
#  4. Vision
# ─────────────────────────────────────────────────────────────

def render_vision_workspace(uploaded_image, provider) -> None:
    ui.page_header("image", "Vision workspace", "Look at an image and ask about it")

    if not uploaded_image:
        ui.empty_state(
            "add_photo_alternate",
            "No image loaded",
            "Attach a PNG, JPG or WEBP from the sidebar to inspect it and ask "
            "questions about what it shows.",
        )
        return

    try:
        from PIL import Image

        uploaded_image.seek(0)
        image = Image.open(uploaded_image)
        image.load()
    except ImportError:
        st.error("Image support needs Pillow. Run: pip install Pillow")
        return
    except Exception as exc:
        st.error(f"Could not open this image: {exc}")
        return

    width, height = image.size
    left, right = st.columns([2, 1], gap="medium")

    with left:
        ui.eyebrow("Preview")
        st.image(image, width="stretch")

    with right:
        ui.eyebrow("Image")
        with st.container(border=True):
            st.markdown(f"**{uploaded_image.name}**")
            st.caption(
                f"{image.format or 'unknown'} · {width}×{height} px · "
                f"{_kb(uploaded_image.size)} · {image.mode}"
            )

        ui.eyebrow("Ask about this")
        _action_button(
            "Describe it", "visibility",
            "Describe this image in detail, including the setting and "
            "anything notable in the background.", "vis_btn_desc",
        )
        _action_button(
            "Read the text", "text_fields",
            "Transcribe all readable text in this image, preserving its "
            "layout where you can.", "vis_btn_ocr",
        )
        _action_button(
            "List what's in it", "search",
            "List the distinct objects visible in this image.", "vis_btn_obj",
        )

        ui.eyebrow("Or ask your own")
        question = st.text_area(
            "Question about the image",
            placeholder="e.g. What does the chart on the left show?",
            key="vis_custom_input",
            height=90,
            label_visibility="collapsed",
        )
        if st.button(
            "Ask",
            icon=":material/send:",
            key="vis_submit_btn",
            type="primary",
            width="stretch",
            disabled=not question.strip(),
        ):
            _to_chat(question.strip())


# ─────────────────────────────────────────────────────────────
#  5. Web
# ─────────────────────────────────────────────────────────────

def render_web_workspace(provider) -> None:
    ui.page_header(
        "travel_explore", "Web workspace", "Search, then have the answer synthesised"
    )

    query = st.text_input(
        "Search the web",
        placeholder="Search topics, news, documentation or facts",
        key="web_workspace_query",
        label_visibility="collapsed",
    )

    if not query.strip():
        ui.empty_state(
            "search",
            "Nothing searched yet",
            "Type a query above. Results appear here, and Omnix can read them "
            "and write you an answer.",
        )
        return

    # Results are cached for ten minutes inside search_results, so typing does
    # not fire a request per keystroke.
    with st.spinner("Searching…"):
        results = search_results(query)

    left, right = st.columns([2.2, 1], gap="medium")

    with left:
        ui.eyebrow(f"{len(results)} result(s)")
        if not results:
            st.warning(search_error() or "No results found for that query.")
        for result in results:
            ui.result_card(
                _host(result["href"]),
                result["title"],
                result["body"],
                result["href"],
            )

    with right:
        ui.eyebrow("Ask about this")
        _action_button(
            "Synthesise an answer", "auto_awesome",
            f"Search the web and write a clear answer to: {query}",
            "btn_synth_web",
        )
        _action_button(
            "Just the facts", "list",
            f"Search the web and give me the key facts about: {query}",
            "btn_facts_web",
        )
        st.caption(
            "Both open the conversation, where the answer is written with "
            "these results as context."
        )


# ─────────────────────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────────────────────

def _kb(size: object) -> str:
    try:
        value = float(size)
    except (TypeError, ValueError):
        return "unknown size"
    if value < 1024:
        return f"{value:.0f} B"
    if value < 1024 * 1024:
        return f"{value / 1024:.1f} KB"
    return f"{value / (1024 * 1024):.1f} MB"


def _host(url: str) -> str:
    """Domain only, which is what tells a reader whether to trust a result."""
    if not url:
        return "unknown source"
    cleaned = url.split("//")[-1]
    return cleaned.split("/")[0].removeprefix("www.")


def _page_list(pages: list[int]) -> str:
    shown = ", ".join(str(p) for p in pages[:5])
    return f"{shown}…" if len(pages) > 5 else shown


def inject_workspace_css() -> None:
    """Deprecated. Styling now lives in config.toml and ``ui.apply_chrome``."""
    return
