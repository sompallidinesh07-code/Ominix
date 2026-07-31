import re


def extract_memory(text):
    """
    Extract useful long-term memories from user messages.
    """

    memories = {}

    patterns = [
        ("name", r"my name is (.+)"),
        ("college", r"i study at (.+)"),
        ("college", r"i am studying at (.+)"),
        ("education", r"i am (.+ student)"),
        ("language", r"i prefer (python|java|c\+\+|javascript)"),
        ("goal", r"i want to become (.+)")
    ]

    lower_text = text.lower()

    for key, pattern in patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            memories[key] = match.group(1).strip()

    return memories