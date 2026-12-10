# Omnix — audit and release notes

Reviewed every module in the repository (`app.py`, the UI layer, storage,
providers, auth, the five workspaces, and the helper modules), plus
`.streamlit/config.toml`, `requirements.txt`, and `.gitignore`.

Legend: **Fixed** = changed in this pass. **Noted** = documented, left as is
because the change would alter behaviour the owner may rely on.

---

## P0 — deployment blockers

1. **Streamlit floor was too low for the APIs in use.** `requirements.txt`
   allowed `streamlit>=1.47`, but `st.space` arrived in **1.51**, and
   `st.container(horizontal=...)` in 1.48. A fresh install could resolve to a
   version where the first page load raised `AttributeError: st.space`.
   *Fixed:* floor raised to `>=1.51,<2` (verified on 1.60/1.63).

2. **The dependency set could not build on a 1 GB host.** PDF retrieval
   required `torch`, `transformers`, `sentence-transformers`,
   `langchain-community`, `langchain-huggingface`, and `faiss-cpu` — roughly
   2 GB before the first request. On Streamlit Community Cloud this fails or
   times out. `numpy`, `pandas`, `pydantic`, and `tiktoken` were unused.
   *Fixed:* retrieval now uses a built-in TF-IDF index (`pdf_chat.LexicalStore`)
   with a local text splitter, so `pypdf` is the only PDF dependency. The heavy
   stack moved to `requirements-extras.txt` and is detected at runtime; if it
   is installed, semantic search is used automatically.

3. **Sign-in was a hard wall.** `show_login_gate()` blocked the app behind
   Firebase email/password. If Email/Password was not enabled for the project —
   or the deployment had no Firebase secrets — there was no way in, and the
   message that explains it (`CONFIGURATION_NOT_FOUND`) was missing from the
   error map.
   *Fixed:* added **Continue as guest**, a warning when no API key is
   configured, the missing error message, and a real **Sign out**.

4. **Two copies of the login code.** `login.py` and `auth/auth.py` were the
   same dialog, already diverged.
   *Fixed:* one implementation in `auth/`; `login.py` is a compatibility shim.

5. **No container image or secrets template.** The README showed a Dockerfile
   that did not exist.
   *Fixed:* added `Dockerfile`, `.dockerignore`, and
   `.streamlit/secrets.toml.example`.

---

## P1 — functional bugs

6. **Provider errors were saved as conversation turns.** When every provider
   failed, the error text was stored as an assistant message and fed back to
   the model as context on every later request. The app kept apologising for a
   problem that had already passed.
   *Fixed:* failures are shown with `st.error` and never persisted; Regenerate
   no longer overwrites a real answer with an error either.

7. **Text attachments were silently ignored.** `notes.md` / `data.txt` were
   classified, shown in the attachment bar, and never sent to the model.
   *Fixed:* `request_manager.build_text_query` plus a `text` branch in the
   prompt pipeline and the spinner label.

8. **Project uploads could exceed the context window.** Every source file in
   the archive was concatenated into one prompt with no ceiling; a large
   project produced a provider error instead of an answer.
   *Fixed:* per-file (40k chars) and total (120k chars) budgets with an explicit
   truncation note in the prompt, so the model is told what it was not given.

9. **Project analysis re-ran on every keystroke.** `render_project_workspace`
   extracted the zip, walked the tree, and read every file on each rerun.
   *Fixed:* extraction, tree, stats, and file reads are cached per archive.

10. **Empty chats accumulated in storage.** Opening the app created and
    persisted a "New chat" row every time, so the sidebar filled with identical
    empty conversations.
    *Fixed:* conversations are written on the first user message; rename, pin,
    and delete skip storage for chats that were never saved.

11. **The "Animate replies" setting did nothing.** It was stored, documented as
    honoured, and never read.
    *Fixed:* `stream_response` animates within a 1.2 s budget when enabled and
    writes instantly when disabled; long answers always render instantly.

12. **Code-task detection used substring matching.** "latest" contains "test",
    "prefix" contains "fix", "platform" contains "form" — the same defect the
    router had already been fixed for.
    *Fixed:* word-boundary patterns, with an explicit "explain …" opener taking
    priority over incidental keywords.

13. **Sign-out could leak the previous account's chats.** Session state is
    cached per browser session; after switching accounts the chat list survived.
    *Fixed:* `reset_session_state()` clears conversations, PDF index, and
    transient prompts on sign-out.

---

## P2 — security and robustness

14. **Zip Slip in project extraction.** `ZipFile.extractall` trusts member
    names, so `../../x` or an absolute path wrote outside the temp directory.
    *Fixed:* every member is validated, symlinks are skipped, and files are
    streamed out with a 20 MB per-file cap.

15. **Zip bombs.** No limit on member count or uncompressed size.
    *Fixed:* 4,000 members / 120 MB uncompressed, with a readable error.

16. **Uploaded text was unbounded.** A 50 MB source file became a 50 MB prompt
    and froze the syntax highlighter.
    *Fixed:* text reads are capped at 200k characters with a truncation marker.

17. **Local messages were not scoped by user.** `db_local.load_messages`,
    `delete_chat`, and `replace_last_assistant_message` filtered by `chat_id`
    only, ignoring the `user_id` argument.
    *Fixed:* all three are scoped to the owner and covered by tests.

18. **Shared storage bucket as a fallback.** `database._user_id()` returned
    `"default_user"` when no identity was available, which two unrelated
    sessions could share.
    *Fixed:* falls back to a per-session id.

19. **Voice temp files were never deleted.** Every spoken reply left an mp3 in
    the temp directory for the life of the host.
    *Fixed:* the clip is read into memory for `st.audio`, then unlinked.

20. **Firebase config is hard-coded as a default** in `config.py` (project
    `ominx-b1711`). These are public web identifiers, not secrets, but a fork
    silently points at the original project.
    *Noted:* documented in `.streamlit/secrets.toml.example` and the README;
    replace them with your own project's values when deploying.

21. **Guest identity travels in the URL** (`?user_id=…`). That is what makes a
    guest session resumable, but anyone with the link can read that history.
    *Noted:* signed-in users are always identified by their Firebase uid, never
    by the query parameter; the sidebar labels the guest session explicitly.

---

## P3 — cleanup and consistency

22. `.gitignore` did not cover `node_modules/`, `*.db-shm`, `*.db-wal`,
    `.pytest_cache/`, or `auth_backup/`. *Fixed.*
23. `package.json` / `package-lock.json` / `node_modules` (a Firebase JS SDK)
    are unused by the Python app. *Noted:* safe to delete; now ignored.
24. Unused imports and helper shims (`inject_glassmorphism_css`,
    `inject_main_chat_css`, `inject_settings_css`) remain so older call sites do
    not break. *Noted.*
25. `README.md` described a different app (CSS cards, PyMuPDF,
    langchain-google-genai, Gemini 2.5, `mini_gemini.db`). *Fixed:* rewritten
    against the code.
26. No tests existed. *Fixed:* `tests/test_omnix.py` (29 offline tests).

---

## Verification performed

* `python -m compileall` over every module — clean.
* `python -m unittest discover -s tests -v` — **29 passed**.
* `streamlit run app.py` on a real server, then driven through the browser:
  guest sign-in, chat/turn, workspace switch (Chat → PDF), sign out; no console
  errors, no server exceptions, `/_stcore/health` = 200.
* `AppTest` smoke runs for every workspace mode, the settings page, a stubbed
  successful turn, a stubbed total-provider-failure turn, and the guest/sign-out
  flow.

## Known limitations

* Web search depends on DuckDuckGo's unofficial endpoint and can be throttled;
  results are cached for ten minutes.

* Dictation needs a microphone and PyAudio, so it is unavailable on cloud hosts.
* On Streamlit Community Cloud, local SQLite storage is lost on restart; cloud
  sync needs the Firebase service account.
* `google-generativeai` is Google's older SDK. It works, but a future move to
  `google-genai` would be a separate change.
