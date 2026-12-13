"""Voice in and out.

``elevenlabs`` was imported at module scope, so a missing package took the
sidebar down with it — and the sidebar is what imports this. Both directions
are optional now: each import happens at the point of use, and every failure
path returns None with a reason available from ``last_error()``.

Playback uses ``st.audio`` rather than a base64 ``<audio>`` tag injected through
``unsafe_allow_html``. The tag worked, but it left the audio invisible with no
way to replay or pause it.
"""

from __future__ import annotations

import logging
import tempfile

logger = logging.getLogger(__name__)

_last_error = ""

VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"
TTS_MODEL = "eleven_multilingual_v2"


def last_error() -> str:
    """Why the last voice call failed, for showing in the UI."""
    return _last_error


def _fail(message: str) -> None:
    global _last_error
    _last_error = message
    logger.info("Voice: %s", message)


# ─────────────────────────────────────────────────────────────
#  Speech in
# ─────────────────────────────────────────────────────────────

def speech_to_text() -> str | None:
    """Listen on the default microphone and transcribe. None if that fails."""
    global _last_error
    _last_error = ""

    try:
        import speech_recognition as sr
    except ImportError:
        _fail("SpeechRecognition isn't installed.")
        return None

    try:
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
        return recognizer.recognize_google(audio)
    except AttributeError:
        # sr.Microphone raises this when PyAudio is missing.
        _fail("PyAudio isn't installed, so the microphone can't be opened.")
    except Exception as exc:
        _fail(str(exc) or type(exc).__name__)
    return None


# ─────────────────────────────────────────────────────────────
#  Speech out
# ─────────────────────────────────────────────────────────────

def get_elevenlabs_client():
    from core.config import ELEVENLABS_API_KEY

    if not ELEVENLABS_API_KEY:
        _fail("ELEVENLABS_API_KEY is not set.")
        return None

    try:
        from elevenlabs.client import ElevenLabs
    except ImportError:
        _fail("elevenlabs isn't installed.")
        return None

    try:
        return ElevenLabs(api_key=ELEVENLABS_API_KEY)
    except Exception as exc:
        _fail(str(exc))
        return None


def text_to_speech(text: str) -> str | None:
    """Render text to an mp3 file. Returns the path, or None."""
    global _last_error
    _last_error = ""

    if not text or not text.strip():
        return None

    client = get_elevenlabs_client()
    if client is None:
        return None

    try:
        audio = client.text_to_speech.convert(
            voice_id=VOICE_ID, model_id=TTS_MODEL, text=text
        )
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as handle:
            for chunk in audio:
                handle.write(chunk)
            return handle.name
    except Exception as exc:
        _fail(str(exc))
        return None


def play_audio(audio_file: str) -> None:
    """Play a generated clip with the native audio player, then remove it.

    ``text_to_speech`` writes to a named temp file. Streamlit only needs the
    bytes, so the clip is read here and the file deleted in a ``finally`` —
    otherwise every spoken reply left an mp3 in the temp directory for the
    lifetime of the host.
    """
    import os

    import streamlit as st

    try:
        with open(audio_file, "rb") as handle:
            audio = handle.read()
        st.audio(audio, format="audio/mp3", autoplay=True)
    except OSError as exc:
        _fail(str(exc))
    finally:
        try:
            os.unlink(audio_file)
        except OSError:
            pass
