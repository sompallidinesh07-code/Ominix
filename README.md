# 🟣 Omnix — Multi-Provider AI Workspace

**Live app:** https://ominix.streamlit.app/


A Streamlit workspace for chatting with Gemini, Groq, and OpenRouter — with
document Q&A, code and project review, image understanding, voice I/O, web
search, and persistent memory.

This file describes the app as it is now. The previous README described a
different one: CSS cards that no longer exist, `PyMuPDF` and
`langchain-google-genai` which the code never imported, Gemini 2.5 (the code
targets 2.0/1.5), and a SQLite schema named for the project's earlier life.

---

## Features

| Feature | Description |
|---|---|
| 💬 **Multi-provider chat** | Gemini, Groq, OpenRouter, or **Auto**, which tries each in turn and uses the first that answers |
| 📄 **PDF chat** | Ask questions about an uploaded PDF; retrieval is built in, no model download required |
| 💻 **Code workspace** | Read a source file, search inside it, and ask for explanation, review, or tests |
| 📦 **Project workspace** | Upload a `.zip`, see measured structure and stats, and ask for a review |
| 🖼️ **Vision** | Ask Gemini about an uploaded image |
| 🌐 **Web workspace** | DuckDuckGo search, then a synthesised answer with sources |
| 🧠 **Memory** | Facts you mention are extracted, stored, and added to later prompts |
| 🗂️ **Chat history** | Pin, rename, search, and delete conversations; export as text, Markdown, or PDF |
| 🎙️ **Voice** | Dictation via SpeechRecognition, spoken replies via ElevenLabs (both optional) |
| 🔐 **Sign-in** | Firebase email/password, or continue as a guest |

---

## Architecture

```
app.py                    # Request pipeline and page composition
config.py                 # Keys and config from st.secrets, then .env
llm_manager.py            # Provider wrappers + fallback + error reporting
router.py                 # Word-boundary intent detection (chat / pdf / web)
request_manager.py        # Prompt assembly per attachment type
streaming.py              # Animated (or instant) answer rendering

ui.py                     # Stylesheet hooks and shared components
sidebar.py                # Model picker, chat list, uploads, session
chat_ui.py                # Message rendering and welcome screen
workspaces.py             # PDF, Code, Project, Vision, Web panels
settings_page.py          # Settings (only settings the app reads)

auth/                     # Firebase sign-in + guest mode
login.py                  # Compatibility shim over auth/
database.py               # Storage facade with automatic local fallback
db_local.py               # SQLite: chats, messages, memories
chat_manager.py           # Session view of conversations
conversation_manager.py   # History -> prompt text
memory_extractor.py       # Rule-based fact extraction
memory_manager.py         # Memory facade

pdf_chat.py               # PDF extraction + lexical (or optional semantic) index
project_analyzer.py       # Safe zip extraction, tree, stats, prompt budget
attachment_manager.py     # File classification and text reads
code_assistant.py         # Code-task detection and prompt templates
web_search.py             # Cached DuckDuckGo search
export_chat.py            # txt / Markdown / PDF export
vision_chat.py            # Gemini vision
voice_chat.py             # Transcription and TTS
error_handler.py          # safe_execute helper
```

---

## Quick start

```bash
git clone <your-repo>
cd <your-project-folder>
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501. The first screen offers **Sign in** or
**Continue as guest** — no Firebase project is required to use the app.

### Configuration

Keys are read from `.streamlit/secrets.toml` first, then environment variables.
Copy the template:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

At minimum, set one of `GEMINI_API_KEY`, `GROQ_API_KEY`, or
`OPENROUTER_API_KEY`. Everything else is optional:

| Key | Needed for |
|---|---|
| `GEMINI_API_KEY` | Gemini answers, image analysis |
| `GROQ_API_KEY` | Groq answers |
| `OPENROUTER_API_KEY` | OpenRouter answers |
| `ELEVENLABS_API_KEY` | Spoken replies |
| `FIREBASE_*` | Email/password sign-in (public web config) |
| `[firebase]` service account | Syncing chats to the Realtime Database |

Never commit `.streamlit/secrets.toml` or `.env`; both are in `.gitignore`.

### Storage

* **Default:** local SQLite (`omnix_local.db`) in the project directory. The
  sidebar says *Saved on this device*.
* **With a Firebase service account:** chats and memory sync to the Realtime
  Database and the sidebar says *Synced to Firebase Realtime Database*.
  If Firebase is unreachable the app degrades to local storage and says why
  instead of failing to start.

SQLite does **not** persist across restarts on Streamlit Community Cloud.
Configure Firebase if chat history has to survive a redeploy.

### PDF retrieval

Two modes, chosen at runtime:

* **Keyword (default):** a small TF-IDF index built in-process. Zero extra
  dependencies, instant, works on a 1 GB host.
* **Semantic (optional):** `pip install -r requirements-extras.txt` adds
  sentence-transformers + FAISS (roughly 2 GB, model downloaded on first use).
  The app detects it and upgrades automatically; it falls back on its own if
  the model cannot load.

---

## Deployment

### Render (Docker)

1. Push the prepared repository to GitHub and create a Render **Web Service**
   from the repository using the Docker runtime and the root `Dockerfile`.
2. The image listens on Render's injected `PORT`; set the service health-check
   path to `/_stcore/health`.
3. Add `GEMINI_API_KEY`, `GROQ_API_KEY`, and `OPENROUTER_API_KEY` in Render's
   environment settings. The app uses whichever configured provider is
   selected.
4. For Firebase, create a Realtime Database and enable Email/Password under
   Firebase Authentication. Add `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`,
   `FIREBASE_DATABASE_URL`, `FIREBASE_PROJECT_ID`, `FIREBASE_APP_ID`, and
   `FIREBASE_SERVICE_ACCOUNT_JSON` to Render's environment settings. The last
   value is the full service-account JSON object; keep it private.
5. Choose a Render plan with enough memory and disk for the 3.28 GB image and
   semantic embeddings. If you attach a persistent disk at `/var/data`, set
   `HF_HOME=/var/data/huggingface` to retain the model cache between deploys.
   Chat history is stored in Firebase, not that disk.

Never commit provider keys or the service-account JSON. If the Firebase
service-account JSON is difficult to enter as an environment variable, the
existing `.streamlit/secrets.toml` mount method remains available for Docker
hosts that support secret files.

### Streamlit Community Cloud

1. Push the repo to GitHub. `.env`, `.streamlit/secrets.toml`, databases, and
   `node_modules` are ignored.
2. [share.streamlit.io](https://share.streamlit.io) → **New app** → pick the
   repo and `app.py`.
3. Add the keys from `.streamlit/secrets.toml.example` under
   **Settings → Secrets**, then deploy.
4. Optionally paste the `[firebase]` service-account block for cloud sync.

`requirements.txt` is deliberately lean so the build fits the free tier; do
**not** install `requirements-extras.txt` there unless the app has the memory
for it.

### Docker

```bash
docker build -t omnix .
docker run -p 8501:8501 --env-file .env \
  -v omnix-hf-cache:/root/.cache/huggingface omnix

# with Firebase sync
docker run -p 8501:8501 --env-file .env \
  -v "$PWD/.streamlit/secrets.toml:/app/.streamlit/secrets.toml:ro" \
  -v omnix-hf-cache:/root/.cache/huggingface omnix
```

The image runs on `python:3.12-slim`, installs both `requirements.txt` and
`requirements-extras.txt`, and uses CPU-only PyTorch (no GPU/CUDA packages).
It ships a healthcheck against `/_stcore/health` and listens on `$PORT` when
the host supplies it (otherwise port 8501). PDF embedding downloads its model
on first use; the named volume keeps that model cache across container
recreations. This image uses more memory and disk than the lightweight
Community Cloud setup.

### Notes for any host

* Voice **input** needs a microphone and PyAudio; it is skipped gracefully when
  unavailable (including on cloud hosts).
* Uploads are capped at 50 MB (`.streamlit/config.toml`).
* Project archives are capped at 4,000 files / 120 MB uncompressed, and prompt
  text is capped at 120k characters. Larger uploads are rejected with a message
  rather than a provider error.
* The app needs one provider key to answer anything. With none configured, the
  reply explains which key each provider is missing.

---

## Tests

```bash
python -m unittest discover -s tests -v
```

The suite is offline and covers routing, code-task detection, memory
extraction, SQLite scoping, PDF chunking and retrieval, archive safety
(Zip Slip is rejected), prompt budgets, and attachment handling.

For a UI smoke test without a model key:

```bash
python -c "from streamlit.testing.v1 import AppTest; at=AppTest.from_file('app.py', default_timeout=120); at.session_state['guest_mode']=True; at.run(); print([e.value for e in at.exception], len(at.chat_input))"
```

---

## License

MIT.
