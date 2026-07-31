
import tempfile

try:
    import speech_recognition as sr
except ImportError:
    sr = None

from elevenlabs.client import ElevenLabs

from config import ELEVENLABS_API_KEY


def get_elevenlabs_client():
    if not ELEVENLABS_API_KEY:
        return None
    try:
        return ElevenLabs(api_key=ELEVENLABS_API_KEY)
    except Exception as e:
        print("ElevenLabs init error:", e)
        return None


def speech_to_text():

    if sr is None:
        print("SpeechRecognition not installed.")
        return None

    try:
        recognizer = sr.Recognizer()

        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.5
            )

            audio = recognizer.listen(
                source,
                timeout=5,
                phrase_time_limit=10
            )

        return recognizer.recognize_google(audio)

    except Exception as e:
        print("Voice input unavailable:", e)
        return None


def text_to_speech(text):
    client = get_elevenlabs_client()
    if not client:
        return None

    try:
        audio = client.text_to_speech.convert(
            voice_id="JBFqnCBsd6RMkjVDRZzb",
            model_id="eleven_multilingual_v2",
            text=text
        )

        temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".mp3"
        )

        for chunk in audio:
            temp_file.write(chunk)

        temp_file.close()

        return temp_file.name

    except Exception as e:
        print("ElevenLabs Error:", e)
        return None

import base64
import streamlit as st


def play_audio(audio_file):

    with open(audio_file, "rb") as f:
        audio_bytes = f.read()

    audio_base64 = base64.b64encode(audio_bytes).decode()

    st.markdown(
        f"""
        <audio autoplay style="display:none;">
            <source src="data:audio/mp3;base64,{audio_base64}" type="audio/mp3">
        </audio>
        """,
        unsafe_allow_html=True,
    )