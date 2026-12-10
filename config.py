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

def _firebase_setting(key, default):
    value = get_secret(key)
    if value is None or str(value).strip().lower() in {"", "none", "null"}:
        return default
    return value


# Firebase web-app configuration identifies the project. Server-side access
# still requires the Admin SDK service account in Streamlit secrets.
FIREBASE_CONFIG = {
    "apiKey": _firebase_setting("FIREBASE_API_KEY", "AIzaSyDg325HYucu8DL6f9J_3VAQS3BdcR6WdS4"),
    "authDomain": _firebase_setting("FIREBASE_AUTH_DOMAIN", "ominx-b1711.firebaseapp.com"),
    "databaseURL": _firebase_setting("FIREBASE_DATABASE_URL", "https://ominx-b1711-default-rtdb.asia-southeast1.firebasedatabase.app"),
    "projectId": _firebase_setting("FIREBASE_PROJECT_ID", "ominx-b1711"),
    "storageBucket": _firebase_setting("FIREBASE_STORAGE_BUCKET", "ominx-b1711.firebasestorage.app"),
    "messagingSenderId": _firebase_setting("FIREBASE_MESSAGING_SENDER_ID", "1076776218259"),
    "appId": _firebase_setting("FIREBASE_APP_ID", "1:1076776218259:web:da36cefb04afb4bbad2766"),
    "measurementId": _firebase_setting("FIREBASE_MEASUREMENT_ID", "G-3Z55917XJH"),
}