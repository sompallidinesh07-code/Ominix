def detect_task(
    prompt,
    has_pdf=False,
    has_image=False
):

    # Handle empty prompt
    if not prompt:
        return "chat"

    prompt = prompt.lower()

    if has_image:
        return "vision"

    if has_pdf:
        return "pdf"

    web_words = [
        "today",
        "latest",
        "current",
        "news",
        "weather",
        "gold",
        "stock",
        "ipl",
        "live",
        "price",
        "score",
        "result"
    ]

    for word in web_words:
        if word in prompt:
            return "web"

    return "chat"