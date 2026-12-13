"""Image understanding via Gemini Vision.

Both imports were at module scope before, and ``genai.configure`` was never
called here — vision only worked because importing ``llm_manager`` happened to
configure the SDK as a side effect. Configuring here makes the module work on
its own, and the lazy imports mean a machine without Pillow still runs the app.
"""

from __future__ import annotations

import logging

from core.config import GEMINI_API_KEY
from core.llm_manager import GEMINI_MODELS

logger = logging.getLogger(__name__)

DEFAULT_PROMPT = "Describe this image in detail."


def process_image(uploaded_image, image_prompt: str = "") -> str:
    """Answer a question about an image. Returns a message on failure."""
    if uploaded_image is None:
        return "No image to look at."

    if not GEMINI_API_KEY:
        return (
            "Image analysis needs a Gemini key. Add `GEMINI_API_KEY` to "
            "`.streamlit/secrets.toml` or a `.env` file, then reload."
        )

    try:
        import google.generativeai as genai
        from PIL import Image
    except ImportError as exc:
        return (
            "Image analysis needs Pillow and google-generativeai.\n\n"
            f"Run `pip install -r requirements.txt` and try again. ({exc})"
        )

    try:
        uploaded_image.seek(0)
        image = Image.open(uploaded_image)
        image.load()  # decode now, so a truncated file fails here and not later
    except Exception as exc:
        return f"That image couldn't be opened: {exc}"

    genai.configure(api_key=GEMINI_API_KEY)
    prompt = (image_prompt or "").strip() or DEFAULT_PROMPT

    last_error: Exception | None = None
    for name in GEMINI_MODELS:
        try:
            model = genai.GenerativeModel(name)
            response = model.generate_content([prompt, image])
            if response.text and response.text.strip():
                return response.text
        except Exception as exc:
            logger.info("Vision model %s unavailable: %s", name, exc)
            last_error = exc

    return (
        "Gemini couldn't analyse that image right now — most often a quota "
        f"limit. Try again shortly, or use a different key. ({last_error})"
    )
