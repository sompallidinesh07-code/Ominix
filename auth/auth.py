"""Firebase email/password and Google sign-in, with a guest path.

The login dialog used to be a hard wall. If Firebase Email/Password sign-in was
not enabled for the project — or the deployment had no Firebase secrets at all —
every route through the app ended at the same modal, and the one error that
explained why (``CONFIGURATION_NOT_FOUND``) was missing from the message map.
Guest mode keeps the app usable with no Firebase setup: chats are then stored
in the local SQLite database, and signing in still enables cloud sync.

Only the guest path writes its id into the URL, because that id *is* the guest's
only handle on their history. A signed-in user is always identified by the uid
Firebase returns, never by a query parameter.
"""

from __future__ import annotations

import re
import uuid
import json

import requests
import streamlit as st
import streamlit.components.v1 as components

from core.config import FIREBASE_CONFIG

GUEST_KEY = "guest_mode"
USER_KEY = "firebase_user"


def _firebase_error(response: requests.Response) -> str:
    try:
        code = response.json().get("error", {}).get("message", "")
    except ValueError:
        code = ""
    return {
        "EMAIL_EXISTS": "An account with this email already exists.",
        "EMAIL_NOT_FOUND": "No account was found for this email.",
        "INVALID_PASSWORD": "The email or password is incorrect.",
        "INVALID_LOGIN_CREDENTIALS": "The email or password is incorrect.",
        "MISSING_EMAIL": "Enter a valid email address.",
        "MISSING_PASSWORD": "Enter your password.",
        "INVALID_EMAIL": "Enter a valid email address.",
        "WEAK_PASSWORD": "Use at least 8 characters, including a special character.",
        "OPERATION_NOT_ALLOWED": (
            "This sign-in provider is not enabled for this Firebase project."
        ),
        "USER_DISABLED": "This account has been disabled.",
        "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Wait a minute and try again.",
        "CONFIGURATION_NOT_FOUND": (
            "Firebase Email/Password sign-in is not enabled for this project. "
            "Enable it in Firebase Console > Authentication > Sign-in method, "
            "or continue as a guest."
        ),
    }.get(code, "Firebase could not complete the request. Check your connection.")


def _valid_password(password: str) -> bool:
    return len(password) >= 8 and bool(re.search(r"[^A-Za-z0-9]", password))


def _send_password_reset(email: str) -> bool:
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
        st.error("Enter a valid email address.")
        return False

    api_key = FIREBASE_CONFIG.get("apiKey", "")
    if not api_key:
        st.error("Password reset is unavailable because Firebase is not configured.")
        return False

    url = (
        "https://identitytoolkit.googleapis.com/v1/accounts:"
        f"sendOobCode?key={api_key}"
    )
    try:
        response = requests.post(
            url,
            json={"requestType": "PASSWORD_RESET", "email": email.strip()},
            timeout=10,
        )
    except requests.RequestException:
        st.error("Could not reach Firebase. Check your connection and try again.")
        return False

    if not response.ok:
        st.error(_firebase_error(response))
        return False

    st.success("Password reset email sent. Check your inbox and spam folder.")
    return True


def _lookup_google_account(id_token: str) -> dict | None:
    api_key = FIREBASE_CONFIG.get("apiKey", "")
    if not api_key or not id_token:
        return None

    url = (
        "https://identitytoolkit.googleapis.com/v1/accounts:"
        f"lookup?key={api_key}"
    )
    try:
        response = requests.post(url, json={"idToken": id_token}, timeout=10)
    except requests.RequestException:
        return None

    if not response.ok:
        return None

    users = response.json().get("users", [])
    return users[0] if users else None


def _consume_google_callback() -> None:
    id_token = st.query_params.get("omnix_google_id_token")
    if not id_token:
        return

    account = _lookup_google_account(id_token)
    st.query_params.pop("omnix_google_id_token", None)
    if not account:
        st.error("Google sign-in could not be verified. Please try again.")
        return

    st.session_state[USER_KEY] = {
        "id": account["localId"],
        "email": account.get("email", ""),
        "id_token": id_token,
    }
    st.session_state.pop(GUEST_KEY, None)
    st.rerun()


def _render_google_button() -> None:
    config = json.dumps(
        {
            "apiKey": FIREBASE_CONFIG.get("apiKey", ""),
            "authDomain": FIREBASE_CONFIG.get("authDomain", ""),
            "projectId": FIREBASE_CONFIG.get("projectId", ""),
            "appId": FIREBASE_CONFIG.get("appId", ""),
        }
    )
    components.html(
        f"""
        <style>
        .omnix-google {{
            width:100%; min-height:40px; border-radius:8px;
            border:1px solid #27272A; background:#18181D; color:#FAFAFA;
            font-family:Inter, sans-serif; font-size:14px; font-weight:600;
            display:flex; align-items:center; justify-content:center; gap:10px;
            cursor:pointer;
        }}
        .omnix-google:hover {{ border-color:#DC2626; background:#202027; }}
        .omnix-google:disabled {{ cursor:wait; opacity:.65; }}
        </style>
        <button class="omnix-google" id="omnix-google-login" type="button">
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">
                <path fill="#4285F4" d="M17.64 9.2c0-.64-.06-1.26-.16-1.84H9v3.48h4.84a4.14 4.14 0 01-1.8 2.72v2.26h2.92c1.71-1.58 2.68-3.9 2.68-6.62z"/>
                <path fill="#34A853" d="M9 18c2.43 0 4.47-.8 5.96-2.18l-2.92-2.26c-.8.54-1.84.86-3.04.86-2.35 0-4.34-1.59-5.05-3.72H.96v2.33A9 9 0 009 18z"/>
                <path fill="#FBBC05" d="M3.95 10.7A5.4 5.4 0 013.67 9c0-.59.1-1.16.28-1.7V4.97H.96A9 9 0 000 9c0 1.45.35 2.82.96 4.03l2.99-2.33z"/>
                <path fill="#EA4335" d="M9 3.58c1.32 0 2.5.45 3.44 1.34l2.58-2.58A8.67 8.67 0 009 0 9 9 0 00.96 4.97l2.99 2.33C4.66 5.17 6.65 3.58 9 3.58z"/>
            </svg>
            <span>Continue with Google</span>
        </button>
        <script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js"></script>
        <script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-auth-compat.js"></script>
        <script>
        (() => {{
            const config = {config};
            const button = document.getElementById("omnix-google-login");
            if (!config.apiKey || typeof firebase === "undefined") {{
                button.disabled = true;
                button.title = "Firebase is not configured";
                return;
            }}
            if (!firebase.apps.length) firebase.initializeApp(config);
            const auth = firebase.auth();

            auth.getRedirectResult()
                .then(async (result) => {{
                    if (!result || !result.user) return;
                    const token = await result.user.getIdToken();
                    const url = new URL(window.top.location.href);
                    url.searchParams.set("omnix_google_id_token", token);
                    window.top.location.replace(url.toString());
                }})
                .catch((error) => {{
                    if (error && error.code) {{
                        alert(error.message || "Google sign-in failed.");
                    }}
                }});

            button.addEventListener("click", async () => {{
                button.disabled = true;
                try {{
                    await auth.setPersistence(firebase.auth.Auth.Persistence.SESSION);
                    const provider = new firebase.auth.GoogleAuthProvider();
                    provider.setCustomParameters({{ prompt: "select_account" }});
                    await auth.signInWithRedirect(provider);
                }} catch (error) {{
                    button.disabled = false;
                    alert(error && error.message ? error.message : "Google sign-in failed.");
                }}
            }});
        }})();
        </script>
        """,
        height=48,
        scrolling=False,
    )


@st.dialog("Welcome to Omnix")
def _login_dialog() -> None:
    st.html(
        """
        <style>
        [data-testid="stDialog"] {
            border: 1px solid #27272A;
            background: linear-gradient(145deg, #18181D, #09090B) !important;
            box-shadow: 0 24px 80px rgba(0,0,0,.55);
        }
        [data-testid="stDialog"] [data-testid="stDialogHeader"] {
            border-bottom: 1px solid #27272A;
        }
        </style>
        """
    )
    st.html(
        '<div style="margin:.15rem 0 1rem">'
        '<div style="font-size:34px;line-height:1;font-weight:700;color:#FAFAFA;">'
        '<span style="color:#DC2626;">●</span> OMNIX'
        '</div>'
        '<div style="margin-top:.55rem;color:#A1A1AA;font-size:14px;">'
        'A focused workspace for chat and multimodal AI.'
        '</div></div>'
    )
    st.caption("Sign in to keep your chats synced, or continue as a guest.")

    if not FIREBASE_CONFIG.get("apiKey"):
        st.warning(
            "This deployment has no Firebase web API key, so sign-in is "
            "unavailable. Add FIREBASE_API_KEY to the app secrets, or use a "
            "guest session."
        )

    forgot_password = st.session_state.get("omnix_forgot_password", False)

    if forgot_password:
        st.subheader("Reset password")
        st.caption("Enter your email and we will send you a reset link.")
        with st.form("firebase_reset"):
            reset_email = st.text_input("Email", placeholder="you@example.com")
            reset_submitted = st.form_submit_button(
                "Send reset email",
                type="primary",
                width="stretch",
            )
        if reset_submitted:
            _send_password_reset(reset_email)
        if st.button("Back to sign in", width="stretch"):
            st.session_state["omnix_forgot_password"] = False
            st.rerun()
    else:
        create_account = st.toggle("Create a new account", value=False)
        show_password = st.toggle("Show password", value=False)

        with st.form("firebase_login"):
            email = st.text_input("Email", placeholder="you@example.com")
            password = st.text_input(
                "Password",
                type="default" if show_password else "password",
                placeholder="8+ characters and a special character",
            )
            submitted = st.form_submit_button(
                "Create account" if create_account else "Sign in",
                type="primary",
                width="stretch",
            )

        if submitted:
            with st.spinner("Creating account…" if create_account else "Signing in…"):
                _submit_credentials(email, password, create_account)

        if st.button("Forgot password?", width="stretch", key="omnix-forgot"):
            st.session_state["omnix_forgot_password"] = True
            st.rerun()

        st.divider()
        _render_google_button()

    st.divider()
    if st.button(
        "Continue as guest",
        icon=":material/person_outline:",
        width="stretch",
        key="omnix-guest",
        help="Chats stay in this deployment's local database.",
    ):
        st.session_state[GUEST_KEY] = True
        st.session_state.pop(USER_KEY, None)
        st.rerun()


def _submit_credentials(email: str, password: str, create_account: bool) -> None:
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()):
        st.error("Enter a valid email address.")
        return
    if not _valid_password(password):
        st.error("Password must be at least 8 characters and include a special character.")
        return

    endpoint = "signUp" if create_account else "signInWithPassword"
    url = (
        "https://identitytoolkit.googleapis.com/v1/accounts:"
        f"{endpoint}?key={FIREBASE_CONFIG['apiKey']}"
    )
    try:
        response = requests.post(
            url,
            json={
                "email": email.strip(),
                "password": password,
                "returnSecureToken": True,
            },
            timeout=10,
        )
    except requests.RequestException:
        st.error("Could not reach Firebase. Check your connection and try again.")
        return

    if not response.ok:
        st.error(_firebase_error(response))
        return

    account = response.json()
    st.session_state[USER_KEY] = {
        "id": account["localId"],
        "email": account.get("email", email.strip()),
        "id_token": account.get("idToken", ""),
    }
    st.session_state.pop(GUEST_KEY, None)
    st.rerun()


def show_login_gate() -> bool:
    """Render the sign-in dialog until the user is in. True when allowed."""
    _consume_google_callback()
    if is_logged_in():
        return True
    _login_dialog()
    return False


def get_current_user() -> dict | None:
    """The signed-in account, the guest identity, or None."""
    user = st.session_state.get(USER_KEY)
    if user and user.get("id"):
        return user

    if not st.session_state.get(GUEST_KEY):
        return None

    if "user_id" in st.query_params:
        st.session_state["anon_user_id"] = st.query_params["user_id"]
    elif "anon_user_id" not in st.session_state:
        new_id = str(uuid.uuid4())
        st.session_state["anon_user_id"] = new_id
        st.query_params["user_id"] = new_id

    return {"id": st.session_state["anon_user_id"], "guest": True}


def is_logged_in() -> bool:
    """Signed in, or explicitly continuing as a guest."""
    return bool(st.session_state.get(USER_KEY) or st.session_state.get(GUEST_KEY))


def sign_out() -> None:
    """Forget the identity. Chat state is cleared by the caller."""
    for key in (USER_KEY, GUEST_KEY, "anon_user_id"):
        st.session_state.pop(key, None)
    st.query_params.clear()
