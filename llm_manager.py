"""Model providers: Gemini, Groq, and OpenRouter, with fallback.

Every SDK is imported inside the function that calls it. At module scope — as
before — a missing ``groq`` or ``openai`` package raised ImportError while
``app.py`` was still importing, so the app died at startup over a provider the
user may not even have keys for.

Temperature and response length are now passed through to each SDK. They were
settings the user could change that reached nothing.
"""

from __future__ import annotations

import logging

from config import GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY

logger = logging.getLogger(__name__)

# Tried in order. Google retires model names on a schedule, so a single
# hardcoded name goes stale and takes the provider down with it.
GEMINI_MODELS = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
GROQ_MODEL = "llama-3.3-70b-versatile"
OPENROUTER_MODEL = "meta-llama/llama-3.1-8b-instruct"

DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 2048


class ProviderUnavailable(RuntimeError):
    """Raised when a provider can't be reached: no key, no package, no quota."""


def _clean(temperature: float | None, max_tokens: int | None) -> tuple[float, int]:
    temperature = DEFAULT_TEMPERATURE if temperature is None else float(temperature)
    max_tokens = DEFAULT_MAX_TOKENS if max_tokens is None else int(max_tokens)
    return max(0.0, min(1.0, temperature)), max(64, min(32000, max_tokens))


# ─────────────────────────────────────────────────────────────
#  Providers
# ─────────────────────────────────────────────────────────────

def gemini_response(prompt, temperature=None, max_tokens=None):
    if not GEMINI_API_KEY:
        raise ProviderUnavailable("GEMINI_API_KEY is not set.")

    try:
        import google.generativeai as genai
    except ImportError as exc:
        raise ProviderUnavailable(
            "google-generativeai is not installed."
        ) from exc

    temperature, max_tokens = _clean(temperature, max_tokens)
    genai.configure(api_key=GEMINI_API_KEY)

    config = {"temperature": temperature, "max_output_tokens": max_tokens}
    last_error: Exception | None = None

    for name in GEMINI_MODELS:
        try:
            model = genai.GenerativeModel(name, generation_config=config)
            return model.generate_content(prompt).text
        except Exception as exc:
            logger.info("Gemini model %s unavailable: %s", name, exc)
            last_error = exc

    raise ProviderUnavailable(f"Gemini refused every model: {last_error}")


def groq_response(prompt, temperature=None, max_tokens=None):
    if not GROQ_API_KEY:
        raise ProviderUnavailable("GROQ_API_KEY is not set.")

    try:
        from groq import Groq
    except ImportError as exc:
        raise ProviderUnavailable("groq is not installed.") from exc

    temperature, max_tokens = _clean(temperature, max_tokens)
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


def openrouter_response(prompt, temperature=None, max_tokens=None):
    if not OPENROUTER_API_KEY:
        raise ProviderUnavailable("OPENROUTER_API_KEY is not set.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ProviderUnavailable("openai is not installed.") from exc

    temperature, max_tokens = _clean(temperature, max_tokens)
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
    )
    response = client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


PROVIDERS = {
    "Gemini": gemini_response,
    "Groq": groq_response,
    "OpenRouter": openrouter_response,
}

# Preference order per selection: the chosen provider first, then the others as
# fallbacks, so a dead key degrades instead of failing.
ORDER = {
    "Auto": ["Gemini", "Groq", "OpenRouter"],
    "Gemini": ["Gemini", "Groq", "OpenRouter"],
    "Groq": ["Groq", "OpenRouter", "Gemini"],
    "OpenRouter": ["OpenRouter", "Groq", "Gemini"],
}


# ─────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────

def generate_response(provider, prompt, temperature=None, max_tokens=None):
    """Ask ``provider``, falling back through the others.

    Always returns ``{"provider", "answer", "errors"}``. ``provider`` is
    ``"None"`` when nothing answered, and ``errors`` maps each provider that
    was tried to why it declined — which is what makes a misconfigured install
    diagnosable from the UI instead of from the terminal.
    """
    names = ORDER.get(provider, ORDER["Auto"])
    errors: dict[str, str] = {}

    for name in names:
        try:
            answer = PROVIDERS[name](prompt, temperature, max_tokens)
        except ProviderUnavailable as exc:
            errors[name] = str(exc)
            continue
        except Exception as exc:
            errors[name] = f"{type(exc).__name__}: {exc}"
            logger.warning("%s failed: %s", name, exc)
            continue

        if answer and answer.strip():
            return {"provider": name, "answer": answer, "errors": errors}
        errors[name] = "Returned an empty response."

    return {
        "provider": "None",
        "answer": _explain(errors),
        "errors": errors,
    }


def _explain(errors: dict[str, str]) -> str:
    """Say what went wrong, per provider, instead of 'unavailable'."""
    if not errors:
        return "No model provider is configured."

    lines = "\n".join(f"- **{name}** — {reason}" for name, reason in errors.items())
    return (
        "No provider could answer that.\n\n"
        f"{lines}\n\n"
        "Add the missing keys to `.streamlit/secrets.toml` or a `.env` file, "
        "then reload."
    )


# Kept for older call sites.
def auto_response(prompt):
    return generate_response("Auto", prompt)


def provider_response(provider, prompt):
    return generate_response(provider, prompt)
