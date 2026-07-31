from web_search import build_web_query
from code_assistant import (
    detect_code_task,
    build_code_prompt
)
from attachment_manager import read_code_file
from project_analyzer import (
    extract_project,
    build_project_tree,
    read_project_files,
    build_project_review_prompt
)
import streamlit as st
def build_query(
    prompt,
    tool,
    uploaded_pdf,
    uploaded_code,
    uploaded_project
):

    # -------- CODE -------- #

    if uploaded_code:

        code_content = read_code_file(
            uploaded_code
        )

        code_task = detect_code_task(
            prompt
        )

        code_request = f"""
Filename:
{uploaded_code.name}

Source Code

{code_content}

User Question

{prompt}
"""

        return build_code_prompt(
            code_request,
            code_task
        )

    # -------- PROJECT -------- #

    elif uploaded_project:

        project_path = extract_project(
            uploaded_project
        )

        project_tree = build_project_tree(
            project_path
        )

        project_files = read_project_files(
            project_path
        )

        review_keywords = [
            "review",
            "bug",
            "bugs",
            "improve",
            "security",
            "quality",
            "score",
            "architecture"
        ]

        if any(
            word in prompt.lower()
            for word in review_keywords
        ):

            return build_project_review_prompt(
                project_tree,
                project_files,
                prompt
            )

        return f"""
You are a senior software architect.

PROJECT STRUCTURE

{project_tree}

PROJECT SOURCE FILES

{project_files}

USER QUESTION

{prompt}

Answer only using the uploaded project.
"""

    # -------- PDF -------- #

    elif uploaded_pdf:

        return build_pdf_query(
            prompt,
            uploaded_pdf
        )
    # -------- WEB -------- #
    elif tool == "web":

        return build_web_query(
            prompt
        )

        

    return prompt


def build_pdf_query(prompt, uploaded_pdf):

    if (
        "vector_store" not in st.session_state
        or st.session_state.vector_store is None
    ):

        return f"""
The user uploaded a PDF named:

{uploaded_pdf.name}

No readable text could be extracted from the PDF.

Explain that the PDF may be scanned, image-based,
empty, or contain no extractable text.

Ask the user to upload a text-based PDF.
"""

    summary_keywords = [
        "what is this pdf about",
        "what is pdf about",
        "summarize",
        "summary",
        "overview",
        "explain this pdf",
        "describe this pdf",
        "what is this document about"
    ]

    is_summary_request = any(
        keyword in prompt.lower()
        for keyword in summary_keywords
    )

    if is_summary_request:
        docs = st.session_state.vector_store.similarity_search(
            "",
            k=20
        )
    else:
        docs = st.session_state.vector_store.similarity_search(
            prompt,
            k=5
        )

    context = "\n\n".join(
        doc.page_content
        for doc in docs
    )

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
"""