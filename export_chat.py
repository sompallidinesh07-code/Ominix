from chat_manager import get_messages
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
import tempfile


def export_txt():

    messages = get_messages()

    text = ""

    for msg in messages:

        role = msg["role"].capitalize()

        text += f"{role}: {msg['content']}\n\n"

    return text
def export_markdown():

    messages = get_messages()

    md = "# Mini Gemini Chat\n\n"

    for msg in messages:

        if msg["role"] == "user":

            md += f"## 👤 User\n\n{msg['content']}\n\n"

        else:

            md += f"## 🤖 Assistant\n\n{msg['content']}\n\n"

    return md
def export_pdf():

    messages = get_messages()

    temp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".pdf"
    )

    doc = SimpleDocTemplate(temp.name)

    styles = getSampleStyleSheet()

    story = []

    story.append(
        Paragraph("<b>Mini Gemini Chat</b>", styles["Title"])
    )

    for msg in messages:

        role = "User" if msg["role"] == "user" else "Assistant"

        story.append(
            Paragraph(
                f"<b>{role}</b>",
                styles["Heading2"]
            )
        )

        story.append(
            Paragraph(
                msg["content"],
                styles["BodyText"]
            )
        )

    doc.build(story)

    return temp.name