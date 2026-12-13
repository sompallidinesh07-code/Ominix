"""Classify an uploaded file and read it as text when it is text.

Everything sent to a model passes through here, so the reads are capped: the
uploader accepts 50 MB (see .streamlit/config.toml) and a 50 MB source file
would otherwise become a prompt ten times larger than any provider will take,
and freeze the browser trying to syntax-highlight it.
"""

from __future__ import annotations

CODE_EXTENSIONS = {
    "py", "java", "js", "ts", "tsx", "jsx", "c", "cpp", "h", "hpp",
    "html", "css", "sql", "json",
}

TEXT_EXTENSIONS = {"txt", "md"}

IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

PROJECT_EXTENSIONS = {"zip"}

# Characters, not bytes: roughly 200k tokens, still under every provider's
# context window once memory and conversation history are added.
MAX_TEXT_CHARS = 200_000

TRUNCATION_NOTE = "\n\n[... truncated: the file is longer than the model can read in one request. Ask about a smaller section for detail ...]"


def get_file_extension(uploaded_file):
    if not uploaded_file:
        return None

    file_name = getattr(uploaded_file, "name", "") or ""
    if "." not in file_name:
        return None
    return file_name.rsplit(".", 1)[-1].lower()


def detect_attachment_type(uploaded_file):
    extension = get_file_extension(uploaded_file)
    if extension is None:
        return None
    if extension == "pdf":
        return "pdf"
    if extension in IMAGE_EXTENSIONS:
        return "image"
    if extension in PROJECT_EXTENSIONS:
        return "project"
    if extension in CODE_EXTENSIONS:
        return "code"
    if extension in TEXT_EXTENSIONS:
        return "text"
    return "unknown"


def _truncate(text: str) -> str:
    if len(text) <= MAX_TEXT_CHARS:
        return text
    return text[:MAX_TEXT_CHARS] + TRUNCATION_NOTE


def read_code_file(uploaded_file):
    """Read an uploaded file as text, or return None.

    UTF-8 first, then latin-1: source files are almost always UTF-8, and
    latin-1 is the closest thing to a lossless fallback that never raises.
    """
    if not uploaded_file:
        return None

    for encoding in ("utf-8", "latin-1"):
        try:
            uploaded_file.seek(0)
            data = uploaded_file.read()
            if isinstance(data, bytes):
                text = data.decode(encoding)
            else:
                text = str(data)
            uploaded_file.seek(0)
            return _truncate(text)
        except (UnicodeDecodeError, LookupError):
            continue
        except Exception:
            break

    try:
        uploaded_file.seek(0)
    except Exception:
        pass
    return None


def process_uploaded_file(uploaded_file):
    """Return uploaded files categorised by type."""
    attachments = {
        "pdf": None,
        "image": None,
        "code": None,
        "text": None,
        "project": None,
    }

    if uploaded_file is None:
        return attachments

    attachment_type = detect_attachment_type(uploaded_file)
    if attachment_type in attachments:
        attachments[attachment_type] = uploaded_file

    return attachments
