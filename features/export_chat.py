"""Export the open conversation as text, Markdown, or PDF.

``reportlab`` is imported inside ``export_pdf`` rather than at module scope.
At module scope a missing reportlab took down the whole sidebar — the import
ran as soon as anything touched this file, so a user who only wanted the
Markdown export got an ImportError instead.

``export_pdf`` also escapes message content now. reportlab's Paragraph parses
a small HTML dialect, so any answer containing ``<`` or ``&`` — which is most
answers with code in them — used to raise a parse error mid-build.
"""

from __future__ import annotations

from datetime import datetime
from html import escape

from chat.chat_manager import get_current_chat, get_messages

TITLE = "Omnix conversation"


def _chat_title() -> str:
    try:
        return get_current_chat().get("title") or TITLE
    except Exception:
        return TITLE


def _stamp() -> str:
    return datetime.now().strftime("%d %b %Y, %H:%M")


def export_txt() -> str:
    lines = [_chat_title(), _stamp(), ""]
    for message in get_messages():
        speaker = "You" if message.get("role") == "user" else "Omnix"
        lines.append(f"{speaker}:")
        lines.append(message.get("content") or "")
        lines.append("")
    return "\n".join(lines)


def export_markdown() -> str:
    parts = [f"# {_chat_title()}", "", f"*Exported {_stamp()}*", ""]
    for message in get_messages():
        speaker = "You" if message.get("role") == "user" else "Omnix"
        parts.append(f"### {speaker}")
        parts.append("")
        parts.append(message.get("content") or "")
        parts.append("")
    return "\n".join(parts)


def export_pdf() -> bytes:
    """Render the conversation to PDF bytes.

    Returns bytes rather than a temp-file path so the caller can hand them
    straight to ``st.download_button`` without leaving a file handle open.
    Raises ImportError if reportlab is missing; the caller reports that.
    """
    import io

    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=_chat_title(),
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    base = getSampleStyleSheet()
    speaker_style = ParagraphStyle(
        "Speaker",
        parent=base["Heading4"],
        spaceBefore=14,
        spaceAfter=4,
        textColor="#4C1D95",
    )
    body_style = ParagraphStyle(
        "Body",
        parent=base["BodyText"],
        alignment=TA_LEFT,
        leading=15,
    )

    story = [
        Paragraph(escape(_chat_title()), base["Title"]),
        Paragraph(f"Exported {_stamp()}", base["Italic"]),
        Spacer(1, 12),
    ]

    for message in get_messages():
        speaker = "You" if message.get("role") == "user" else "Omnix"
        story.append(Paragraph(speaker, speaker_style))
        for block in (message.get("content") or "").split("\n\n"):
            block = block.strip()
            if block:
                # <br/> survives escaping, so single newlines stay as breaks.
                story.append(Paragraph(escape(block).replace("\n", "<br/>"), body_style))

    if len(story) == 3:
        story.append(Paragraph("This conversation is empty.", body_style))

    doc.build(story)
    return buffer.getvalue()
