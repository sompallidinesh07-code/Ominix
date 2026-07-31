CODE_EXTENSIONS = {
    "py",
    "java",
    "js",
    "ts",
    "c",
    "cpp",
    "h",
    "hpp",
    "html",
    "css",
    "sql",
    "json"
}


TEXT_EXTENSIONS = {
    "txt",
    "md"
}


IMAGE_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg"
}


def get_file_extension(uploaded_file):

    if not uploaded_file:
        return None

    file_name = uploaded_file.name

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

    if extension in CODE_EXTENSIONS:
        return "code"

    if extension in TEXT_EXTENSIONS:
        return "text"

    if extension == "zip":
        return "project"

    return "unknown"
def read_code_file(uploaded_file):

    if not uploaded_file:
        return None

    try:

        uploaded_file.seek(0)

        file_bytes = uploaded_file.read()

        code = file_bytes.decode(
            "utf-8"
        )

        uploaded_file.seek(0)

        return code

    except UnicodeDecodeError:

        try:

            code = file_bytes.decode(
                "latin-1"
            )

            uploaded_file.seek(0)

            return code

        except Exception:

            uploaded_file.seek(0)

            return None

    except Exception:

        uploaded_file.seek(0)

        return None
def process_uploaded_file(uploaded_file):
    """
    Returns uploaded files categorized by type.
    """

    attachments = {
        "pdf": None,
        "image": None,
        "code": None,
        "text": None,
        "project": None
    }

    if uploaded_file is None:
        return attachments

    attachment_type = detect_attachment_type(uploaded_file)

    if attachment_type in attachments:
        attachments[attachment_type] = uploaded_file

    return attachments
