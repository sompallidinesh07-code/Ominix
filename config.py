import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

def get_secret(key):
    try:
        return st.secrets[key]
    except Exception:
        return os.getenv(key)

GEMINI_API_KEY = get_secret("GEMINI_API_KEY")
GROQ_API_KEY = get_secret("GROQ_API_KEY")
OPENROUTER_API_KEY = get_secret("OPENROUTER_API_KEY")
ELEVENLABS_API_KEY = get_secret("ELEVENLABS_API_KEY")
FIREBASE_SERVICE_ACCOUNT_JSON = get_secret("FIREBASE_SERVICE_ACCOUNT_JSON")

def _firebase_setting(key, default):
    value = get_secret(key)
    if value is None or str(value).strip().lower() in {"", "none", "null"}:
        return default
    return value


# Firebase web-app settings identify the project; never use another project's
# default values when these are not configured.
FIREBASE_CONFIG = {
    "apiKey": _firebase_setting("FIREBASE_API_KEY", ""),
    "authDomain": _firebase_setting("FIREBASE_AUTH_DOMAIN", ""),
    "databaseURL": _firebase_setting("FIREBASE_DATABASE_URL", ""),
    "projectId": _firebase_setting("FIREBASE_PROJECT_ID", ""),
    "storageBucket": _firebase_setting("FIREBASE_STORAGE_BUCKET", ""),
    "messagingSenderId": _firebase_setting("FIREBASE_MESSAGING_SENDER_ID", ""),
    "appId": _firebase_setting("FIREBASE_APP_ID", ""),
    "measurementId": _firebase_setting("FIREBASE_MEASUREMENT_ID", ""),
}