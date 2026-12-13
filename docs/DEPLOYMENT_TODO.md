# Omnix Docker/self-hosted deployment to-do list

Target: Docker/self-hosted with semantic PDF retrieval. Community Cloud items
below are optional and apply only if you change hosting.

## 1. Decide what the deployment needs

- [x] Use Firebase Realtime Database for persistent chat history (selected;
  Firebase project setup and host secrets remain to do; local SQLite data can
  disappear when a container is replaced).
- [x] Use Gemini and Groq as the enabled AI providers.
- [x] Use Firebase email/password sign-in (selected; enable it in Firebase).
- [x] Skip voice features for this deployment.
- [x] Enable semantic PDF retrieval for Docker/self-hosted deployment, which
  has enough memory for its larger dependencies and model download.
- [x] Keep Streamlit Community Cloud on its lightweight dependencies unless
  its allocated memory is confirmed sufficient.

## 2. Prepare the repository

- [x] Confirm the app source, `auth/`, `.streamlit/config.toml`,
  `requirements.txt`, and tests are in the GitHub repository.
- [x] Confirm `.env`, `.streamlit/secrets.toml`, database files, virtual
  environments, `node_modules/`, and ZIP backups are not being committed.
- [x] Confirm `package.json` and `package-lock.json` belong to a separate
  JavaScript app; keep them. They are currently untracked and should be
  included with the intended GitHub push.
- [x] Keep the Python application modules at the repository root; the current
  imports expect that layout.
- [x] Run the regression tests (33 passed):

  ```powershell
  python -m unittest discover -s tests -v
  ```

## 3. Configure and deploy Docker

- [x] Select Render as the hosting platform.
- [x] Add support for `FIREBASE_SERVICE_ACCOUNT_JSON` in platform secrets and
  remove the previous hard-coded Firebase project defaults.
- [ ] Create/configure Firebase Realtime Database and enable Email/Password
  under Firebase Authentication.
- [ ] Add `GEMINI_API_KEY`, `GROQ_API_KEY`, Firebase web config, and
  `FIREBASE_SERVICE_ACCOUNT_JSON` in Render's environment settings.
  Do not put credential values in Git or chat.
- [ ] Choose a Render plan with enough memory and disk for the 3.28 GB image
  and semantic model.
- [ ] Optionally attach a persistent disk at `/var/data` and set
  `HF_HOME=/var/data/huggingface` to keep the PDF model cache across deploys.
- [x] Push the confirmed source to GitHub `main`; Render can build from the
  linked repository.
- [ ] Create a Render Web Service using the root Dockerfile; the image reads
  Render's `PORT` and serves the health endpoint at `/_stcore/health`.
- [ ] Check deployed app logs for dependency, configuration, or startup errors.

## 4. Verify the live app

- [ ] Open the deployed app and verify guest access or Firebase sign-in.
- [x] Send prompts and confirm Gemini and Groq return answers.
- [ ] Test each workspace you plan to use: PDF, code, project, vision, and web.
- [ ] Test chat history, export, and sign-out.
- [ ] Create a chat, recreate the
  container, and confirm the chat remains available.
- [ ] If voice is required, verify spoken replies. Microphone-based input may
  not work on a cloud host.
- [ ] Check logs after testing and resolve any errors before sharing the app.

## Optional: Streamlit Community Cloud

Use this section only if you change from the selected Docker/self-hosted
target. Keep the heavy semantic extras out unless the service plan has enough
memory.

- [ ] Create a Streamlit app from GitHub with `app.py` as the entry point.
- [ ] Add provider keys in the app's Secrets settings.
- [ ] Configure Firebase secrets if Firebase sign-in or persistent storage is
  required.
- [ ] Deploy and verify the hosted app and its logs.

## 5. Docker build and local validation

- [x] Build the image from the repository root.
- [x] Start the app container and confirm its health endpoint returns 200.
- [x] Verify the container honors Render's dynamic `PORT` value.
- [x] Mount a persistent Hugging Face cache volume so the PDF model is not
  downloaded again after each container recreation.
- [x] Confirm semantic retrieval loads and returns a relevant search result.

## Already verified in this checkout

- [x] 33 offline regression tests passed.
- [x] Python compilation completed successfully.
- [x] Streamlit startup smoke test completed with no app exceptions.
- [x] Docker image built successfully with CPU-only PyTorch (~3.28 GB).
- [x] Container health endpoint returned 200; semantic retrieval returned a
  relevant search result.
- [x] Gemini and Groq returned live responses on Render; Firebase sync was
  confirmed and guest chat data survived a browser refresh.
- [ ] Confirm Firebase chat history persists across a Render redeploy.
