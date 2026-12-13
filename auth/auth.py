"""Firebase email/password sign-in, with a guest path.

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

import requests
import streamlit as st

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
        "INVALID_EMAIL": "Enter a valid email address.",
        "WEAK_PASSWORD": "Use at least 8 characters, including a special character.",
        "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Wait a minute and try again.",
        "CONFIGURATION_NOT_FOUND": (
            "Firebase Email/Password sign-in is not enabled for this project. "
            "Enable it in Firebase Console > Authentication > Sign-in method, "
            "or continue as a guest."
        ),
    }.get(code, "Firebase could not complete the request. Check your connection.")


def _valid_password(password: str) -> bool:
    return len(password) >= 8 and bool(re.search(r"[^A-Za-z0-9]", password))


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
