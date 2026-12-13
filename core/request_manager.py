"""Turn a question plus its attachments into the prompt that is sent.

Each branch is one attachment type. The order matters: a source file, a
project archive, a document, and a text file all outrank the router's guess at
"web", because if a file is in hand the question is almost always about it.

Two defects fixed here. Text attachments were classified by
``attachment_manager`` and then never used — a .md or .txt upload showed up in
the attachment bar and was never sent to the model. And project files were
concatenated with no ceiling, so a large archive produced a prompt bigger than
the provider's context window and the request failed with an opaque error;
``read_project_files`` now enforces a character budget.
"""

from __future__ import annotations

import streamlit as st

from features.attachment_manager import read_code_file
from features.code_assistant import build_code_prompt, detect_code_task
from features.project_analyzer import (
    build_project_review_prompt,
    build_project_tree,
    extract_project,
    read_project_files,
)
from features.web_search import build_web_query

REVIEW_KEYWORDS = (
    "review", "bug", "bugs", "improve", "security", "quality", "score",
    "architecture", "refactor", "clean up", "audit", "test",
)


def build_query(
    prompt,
    tool,
    uploaded_pdf,
    uploaded_code,
    uploaded_project,
    uploaded_text=None,
):
    """Build the enriched prompt for the current request."""

    # -------- CODE FILE -------- #
    if uploaded_code:
        code_content = read_code_file(uploaded_code) or ""
        code_task = detect_code_task(prompt)

        code_request = f"""
Filename:
{uploaded_code.name}

Source Code

{code_content}

User Question

{prompt}
"""
        return build_code_prompt(code_request, code_task)

    # -------- PROJECT ARCHIVE -------- #
    if uploaded_project:
        project_path = extract_project(uploaded_project)
        project_tree = build_project_tree(project_path)
        project_files = read_project_files(project_path)

        lowered = (prompt or "").lower()
        if any(keyword in lowered for keyword in REVIEW_KEYWORDS):
            return build_project_review_prompt(project_tree, project_files, prompt)

        return f"""
You are a senior software architect.

PROJECT STRUCTURE

{project_tree}

PROJECT SOURCE FILES

{project_files}

USER QUESTION

{prompt}

Answer only using the uploaded project. If the files above were truncated for
length, say so rather than guessing at code you were not given.
"""

    # -------- PDF -------- #
    if uploaded_pdf:
        return build_pdf_query(prompt, uploaded_pdf)

    # -------- TEXT FILE -------- #
    if uploaded_text:
        return build_text_query(prompt, uploaded_text)

    # -------- WEB -------- #
    if tool == "web":
        return build_web_query(prompt)

    return prompt


def build_pdf_query(prompt, uploaded_pdf):
    store = st.session_state.get("vector_store")
    if store is None:
        return f"""
The user uploaded a PDF named:

{uploaded_pdf.name}

No readable text could be extracted from the PDF.

Explain that the PDF may be scanned, image-based,
empty, or contain no extractable text.

Ask the user to upload a text-based PDF.
"""

    summary_keywords = (
        "what is this pdf about",
        "what is pdf about",
        "summarize",
        "summarise",
        "summary",
        "overview",
        "explain this pdf",
        "describe this pdf",
        "what is this document about",
    )

    is_summary_request = any(
        keyword in (prompt or "").lower() for keyword in summary_keywords
    )

    if is_summary_request:
        # A descriptive query pulls the chunks that read like the substance of
        # the document; an empty one embeds nothing in particular.
        docs = store.similarity_search(
            "the document's main topic, purpose, and key points", k=20
        )
    else:
        docs = store.similarity_search(prompt, k=5)

    context = "\n\n".join(doc.page_content for doc in docs)

    return f"""
You are analyzing an uploaded PDF document.

PDF CONTENT:
{context}

USER QUESTION:
{prompt}

Instructions:
- Answer using the PDF content.
- If the user asks what the PDF is about, summarize the overall document.
- Identify the main topic.
- Identify important points.
- Be clear and concise.
- If the content does not cover the question, say so instead of inventing it.
"""


def build_text_query(prompt, uploaded_text):
    """A plain text or markdown upload, used verbatim as context."""
    content = read_code_file(uploaded_text) or ""
    return f"""
You are reading an uploaded text document.

Filename:
{uploaded_text.name}

Document contents:

{content}

User question:

{prompt}

Answer using the document above. If the document was truncated, say which part
of the answer is limited by that.
"""
