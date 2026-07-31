# 🟣 Omnix — Multi-Provider AI Assistant
 https://ominix.streamlit.app/

> A sleek, glassmorphism-styled AI chat app built with **Streamlit** — supporting Gemini, Groq, and OpenRouter with PDF chat, image analysis, voice I/O, web search, code review, and persistent memory.

---

## ✨ Features

| Feature | Description |
|---|---|
| 💬 **Multi-Provider Chat** | Switch between Gemini 2.5 Flash, Groq (LLaMA 3.3 70B), OpenRouter, or let Auto mode pick the best available |
| 📄 **PDF Chat** | Upload a PDF and ask questions — powered by FAISS vector search |
| 🖼️ **Vision / Image Analysis** | Attach any image and ask Gemini to describe, extract, or reason about it |
| 🎙️ **Voice I/O** | Speak your prompts via microphone (SpeechRecognition) and get TTS replies via ElevenLabs |
| 🌐 **Web Search** | Omnix detects web queries and enriches answers with live DuckDuckGo search results |
| 💻 **Code Assistant** | Attach source files for review, debugging, and explanation |
| 📦 **Project Analyzer** | Upload a `.zip` project archive and get a full structural review |
| 🧠 **Persistent Memory** | Automatically extracts and recalls user facts across sessions (stored in SQLite) |
| 📋 **Copy Button** | One-click copy on every message — right-aligned for user, left-aligned for assistant |
| 🔄 **Regenerate Response** | Replay the last assistant turn with a single click |
| 📤 **Export Chat** | Download conversation history as a formatted file |
| ⚙️ **Settings Page** | Manage API keys, preferences, and app behaviour in-app |
| 🗂️ **Chat History** | Pin, rename, delete, and search past conversations |

---

## 🏗️ Architecture

```
omnix/
├── app.py                  # Main Streamlit entrypoint & orchestrator
├── config.py               # Loads API keys from .env
├── llm_manager.py          # Gemini / Groq / OpenRouter wrappers + auto-fallback
├── router.py               # Intent detection (web / code / pdf / vision / chat)
├── request_manager.py      # Builds enriched prompts per tool
├── streaming.py            # Character-by-character streaming renderer
│
├── chat_ui.py              # All CSS, welcome screen, message renderer, copy button
├── sidebar.py              # Glassmorphism sidebar — history, new chat, provider picker
├── workspaces.py           # Workspace tabs (PDF, Code, Project, Vision, Web)
├── settings_page.py        # In-app settings UI
│
├── database.py             # SQLite — chats, messages, memory
├── chat_manager.py         # CRUD for chats and messages
├── conversation_manager.py # Formats history into LLM-friendly context
├── memory_manager.py       # Read / write persistent user memory
├── memory_extractor.py     # Extracts key facts from user messages via LLM
│
├── pdf_chat.py             # PDF loader + FAISS vector store
├── vision_chat.py          # Gemini vision API wrapper
├── voice_chat.py           # SpeechRecognition + ElevenLabs TTS
├── web_search.py           # DuckDuckGo search query builder
├── code_assistant.py       # Code task detection + prompt builder
├── project_analyzer.py     # Zip extractor + project tree builder
├── attachment_manager.py   # Classifies & routes uploaded files
├── export_chat.py          # Chat export logic
│
├── .env                    # API keys (not committed)
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/your-username/omnix.git
cd omnix
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API keys

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here   # Optional — for TTS
```

> **Note:** At least one of `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENROUTER_API_KEY` is required. The app will automatically fall back to available providers.

### 5. Run the app

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

---

## 🔑 API Keys — Where to Get Them

| Key | Provider | Free Tier |
|---|---|---|
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/app/apikey) | ✅ Yes |
| `GROQ_API_KEY` | [Groq Console](https://console.groq.com/keys) | ✅ Yes |
| `OPENROUTER_API_KEY` | [OpenRouter](https://openrouter.ai/keys) | ✅ Yes (credits) |
| `ELEVENLABS_API_KEY` | [ElevenLabs](https://elevenlabs.io) | ✅ Yes (limited) |

---

## 🤖 AI Providers

| Mode | Primary Model | Fallback Chain |
|---|---|---|
| **Auto** | Gemini 2.5 Flash → Groq LLaMA 3.3 70B → OpenRouter LLaMA 3.1 8B | Tries each in order |
| **Gemini** | Gemini 2.5 Flash (→ 1.5 Flash) | Groq → OpenRouter |
| **Groq** | LLaMA 3.3 70B Versatile | OpenRouter → Gemini |
| **OpenRouter** | LLaMA 3.1 8B Instruct | Groq → Gemini |

---

## 🖥️ Workspaces

Omnix organises tasks into dedicated workspace tabs accessible from the top navigation bar:

- **💬 Chat** — General-purpose AI conversation with memory
- **📄 PDF** — Upload a PDF, ask questions about its contents
- **💻 Code** — Attach a source file for review, debugging, or explanation
- **📦 Project** — Upload a `.zip` archive for full project analysis
- **🖼️ Vision** — Attach an image and ask Gemini about it
- **🌐 Web** — Real-time web-augmented answers via DuckDuckGo

---

## 🧠 Memory System

Omnix automatically extracts facts from your messages (e.g. your name, preferences, goals) and stores them in a local SQLite database. These memories are injected into every future prompt, giving the assistant personalised context across sessions.

---

## 🗂️ Database

All data is stored locally in **`mini_gemini.db`** (SQLite):

- `chats` — conversation sessions (id, title, pinned, timestamp)
- `messages` — all messages per chat (role, content, timestamp)
- `memory` — persistent key-value user facts

---

## 📦 Requirements

Key dependencies (see `requirements.txt` for full list):

```
streamlit
google-generativeai
groq
openai
langchain
langchain-community
langchain-google-genai
faiss-cpu
PyMuPDF
SpeechRecognition
elevenlabs
python-dotenv
duckduckgo-search
```

---

## ☁️ Deployment

### Streamlit Community Cloud

1. Push the repo to GitHub (make sure `.env` is in `.gitignore`)
2. Go to [share.streamlit.io](https://share.streamlit.io) → **New app**
3. Add your API keys under **Secrets** in the dashboard:
   ```toml
   GEMINI_API_KEY = "..."
   GROQ_API_KEY = "..."
   OPENROUTER_API_KEY = "..."
   ELEVENLABS_API_KEY = "..."
   ```
4. Set the main file to `app.py` → **Deploy**

> ⚠️ **Voice input** (`sr.Microphone`) requires local microphone access and is not available on cloud deployments. TTS playback via ElevenLabs works on cloud.

### Docker (optional)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

```bash
docker build -t omnix .
docker run -p 8501:8501 --env-file .env omnix
```

---

## 🛠️ Development

```bash
# Run with auto-reload
streamlit run app.py

# Check for syntax errors
python -c "import py_compile, glob; [py_compile.compile(f, doraise=True) for f in glob.glob('*.py')]"
```

---

## 📁 .gitignore

```
__pycache__/
*.pyc
.env
*.db
*.sqlite3
.venv/
.vscode/
.idea/
```

---

## 📄 License

MIT License — feel free to use, modify, and distribute.

---

Built with ❤️ using Streamlit · Gemini · Groq · OpenRouter
