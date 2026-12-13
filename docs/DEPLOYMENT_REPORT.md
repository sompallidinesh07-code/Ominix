# Omnix status and Streamlit deployment report

## Current status

The project is a Python/Streamlit application. The checked-in app entry point
is `app.py`; its code imports the root-level Python modules and the `auth/`
package. The repository already contains a Dockerfile, Streamlit configuration,
dependency lists, and offline regression tests.

| Area | Status from this checkout |
|---|---|
| Streamlit startup | Passed an `AppTest` smoke run with no app exceptions and one chat input |
| Regression tests | 33 tests passed with `python -m unittest discover -s tests -v` |
| Python syntax | `python -m compileall` completed successfully |
| Local storage | SQLite fallback starts, but local database files are not deployment data |
| Firebase persistence | Firebase sync was confirmed on Render and guest chat data survived a browser refresh; persistence through a redeploy is not yet verified |
| Semantic PDF retrieval | Verified in the Docker image: semantic backend loaded and returned a relevant result |
| AI providers / web search / voice | Gemini and Groq returned live responses on Render; web search and voice have not been live-tested |
| Docker image | Built successfully with CPU-only PyTorch; image size is about 3.28 GB; container health endpoint returned 200 |

The app's documented features include Gemini/Groq chat, PDF/code/project/
image/web workspaces, chat history and export, optional voice, memory, and
guest or Firebase sign-in. A successful startup does not prove that external
provider integrations work; check them independently after configuring
deployment secrets.

## Keep in the GitHub repository

- `app.py` and the Python modules it imports at the repository root.
- `auth/` and `login.py` (the latter is a compatibility shim).
- `.streamlit/config.toml` and `.streamlit/secrets.toml.example`.
- `requirements.txt`; keep `requirements-extras.txt` only if you want the
  optional, larger semantic PDF retrieval stack.
- `README.md`, `tests/`, `.gitignore`, and this `docs/` report.
- `Dockerfile` if you may deploy with Docker. Streamlit Community Cloud does
  not need it.
- The Docker image installs `requirements-extras.txt` and CPU-only PyTorch for
  semantic PDF retrieval. Streamlit Community Cloud continues to use only
  `requirements.txt`.
- Firebase project defaults are blank; provide your own Firebase web settings
  and service account through protected environment variables or the secrets
  file. Do not rely on the previous built-in project identifiers.
- The Docker entry point and health check use the host's `PORT` environment
  variable, with port 8501 as the local default, for Render compatibility.

Keep the current Python modules at the root for now: the app imports them as
top-level modules, and moving them into a package would require updating
imports, tests, and deployment commands together.

## Keep local, but do not deploy or commit

- `.env` and `.streamlit/secrets.toml`: credentials. On Streamlit Community
  Cloud, put the values into **App settings → Secrets** instead.
- `*.db`, `*.sqlite*`, and their journal files: local chat data. Community
  Cloud's local filesystem is not durable across restarts/redeploys; configure
  Firebase if chat history must persist.
- `.venv/`, `node_modules/`, `__pycache__/`, and test/build caches: generated
  environment files, not application source.
- `mini gimine.zip` and `auth_backup/`: local archive/backup. Keep them outside
  the deploy package unless you have a confirmed need to ship them.

`.dockerignore` excludes these local-only and non-runtime files from Docker
build context. `.gitignore` also protects key local data and secrets from Git.
Do not delete databases or backups until you have confirmed they are no longer
needed.

## Separate JavaScript app

The user confirmed that `package.json` and `package-lock.json` belong to a
separate JavaScript app. Preserve and include the two manifests in the GitHub
push. `node_modules/` remains generated local data and should not be committed.
The Docker build excludes the JavaScript manifests and modules.

## Streamlit Community Cloud checklist

1. Push the app source and `requirements.txt` to GitHub.
2. Create a Streamlit app pointing to `app.py`.
3. Configure at least one of `GEMINI_API_KEY` or `GROQ_API_KEY` in the
   deployment's environment settings.
4. Add Firebase web settings and the `[firebase]` service-account block only
   if Firebase authentication/sync is intended. Never commit real values.
5. Deploy, then test sign-in/guest access, a provider-backed response, and any
   persistence requirement. Local SQLite alone is not durable on Community
   Cloud.
6. Leave `requirements-extras.txt` uninstalled on memory-constrained hosting,
   including Streamlit Community Cloud unless its memory is confirmed
   sufficient. The Docker image enables semantic PDF retrieval and is about
   3.28 GB; it downloads the embedding model on first use.

For Docker, build from the repository root with `docker build -t omnix .` and
run the container on port 8501. Provide secrets through the runtime
environment or an appropriately protected secrets mount, not in the image.
