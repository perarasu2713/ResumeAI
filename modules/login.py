"""
Login and sign-up page, and the gate that protects the whole app.

Users can create an account with email and password, or continue with
Google when Google login is configured in Streamlit secrets. After a
log-in their saved work is loaded, so everything is exactly where they
left it.
"""

import logging

import streamlit as st

from config.settings import get_storage_settings, google_login_configured
from services import auth_service, workspace_service
from services.auth_service import AccountUser, AuthError
from services.storage_service import StorageError


logger = logging.getLogger(__name__)

SESSION_USER = "auth_user"

FEATURES = [
    ("✨", "AI resume and cover letter writer", "Tailored to each job, using only your real details."),
    ("🎯", "ATS and recruiter review", "See keyword gaps and clear fixes before you apply."),
    ("🎨", "10 professional templates", "Download matching PDF and Word files in one click."),
    ("💾", "Your work is saved", "Log in from any device and continue where you left off."),
]


# ---------------------------------------------------------------
# Session helpers
# ---------------------------------------------------------------

def current_user():
    data = st.session_state.get(SESSION_USER)
    return AccountUser.from_dict(data) if data else None


def _start_session(user):
    """Remember the user and load their saved work."""

    st.session_state[SESSION_USER] = user.to_dict()
    auth_service.clear_failed_attempts(st.session_state)

    try:
        found = workspace_service.load_into(st.session_state, user)
    except StorageError as error:
        # Log-in still succeeds; the work is saved again on the next change.
        logger.error("Could not load the workspace: %s", error)
        found = False
        st.session_state["login_flash"] = (
            "You are logged in, but your saved work could not be loaded right now. "
            "Please refresh in a moment before making big changes."
        )
    else:
        first = user.name.split()[0] if user.name else ""
        st.session_state["login_flash"] = (
            f"Welcome back{', ' + first if first else ''}! Your saved work is ready."
            if found else
            f"Welcome{', ' + first if first else ''}! Your work saves automatically to your account."
        )

    if st.session_state.get("nav_page") is None:
        st.session_state["nav_page"] = "Dashboard"


def _google_user():
    """The Google account signed in through st.login, if any."""

    if not google_login_configured():
        return None

    try:
        if not st.user.is_logged_in:
            return None
        email = auth_service.normalize_email(st.user.get("email"))
        name = st.user.get("name") or email
    except Exception:
        return None

    return AccountUser(provider="google", email=email, name=name) if email else None


def require_login():
    """
    Return the logged-in user. When nobody is logged in, show the login
    page and stop the script, so no other page can be reached.
    """

    from modules.privacy_policy import is_privacy_request, render_privacy_policy

    # The privacy policy is public: Google requires it for "Continue with Google".
    if is_privacy_request():
        render_privacy_policy()
        st.stop()

    user = current_user()

    if user:
        return user

    google = _google_user()

    if google:
        _start_session(google)
        return google

    render_login_page()
    st.stop()


def log_out():
    """Save, then clear everything from this browser session."""

    user = current_user()

    if user:
        workspace_service.save_if_changed(st.session_state, user)

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    if user and user.provider == "google":
        st.logout()
    else:
        st.rerun()


def delete_account():
    user = current_user()

    if not user:
        return

    auth_service.delete_account(user)

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.session_state["login_notice"] = "Your account and all saved work were deleted."

    if user.provider == "google":
        st.logout()
    else:
        st.rerun()


# ---------------------------------------------------------------
# Page
# ---------------------------------------------------------------

LOGIN_CSS = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] { display: none !important; }
[data-testid="stMainBlockContainer"] { max-width: 1180px; padding-top: 3.2rem; padding-bottom: 2rem; }
.rai-footer { text-align: center; }

.rai-auth-brand {
    height: 100%;
    min-height: 600px;
    border-radius: 22px;
    padding: 40px 40px 34px;
    color: #fff;
    background:
        radial-gradient(circle at 85% 10%, rgba(255,255,255,0.16), transparent 42%),
        radial-gradient(circle at 10% 95%, rgba(129,140,248,0.45), transparent 45%),
        linear-gradient(150deg, #1e1b4b 0%, #3730a3 55%, #4f46e5 100%);
    box-shadow: 0 24px 60px -28px rgba(49, 46, 129, 0.65);
    display: flex;
    flex-direction: column;
}
.rai-auth-logo { display: flex; align-items: center; gap: 12px; font-size: 21px; font-weight: 700; }
.rai-auth-logo i {
    font-style: normal; width: 40px; height: 40px; border-radius: 12px; background: #fff; color: #4f46e5;
    display: inline-flex; align-items: center; justify-content: center; font-size: 19px;
}
.rai-auth-logo span { color: #c7d2fe; }
.rai-auth-title { font-size: 34px; line-height: 1.15; font-weight: 750; margin: 46px 0 12px; letter-spacing: -0.02em; }
.rai-auth-sub { color: #e0e7ff; font-size: 15.5px; line-height: 1.55; max-width: 430px; }
.rai-auth-features { margin-top: 30px; display: grid; gap: 16px; }
.rai-auth-feature { display: flex; gap: 14px; align-items: flex-start; }
.rai-auth-feature i {
    font-style: normal; flex: none; width: 38px; height: 38px; border-radius: 11px;
    background: rgba(255,255,255,0.14); display: inline-flex; align-items: center; justify-content: center; font-size: 17px;
}
.rai-auth-feature b { display: block; font-size: 14.5px; }
.rai-auth-feature span { color: #c7d2fe; font-size: 13px; }
.rai-auth-trust { margin-top: auto; padding-top: 28px; font-size: 12.5px; color: #c7d2fe; display: flex; gap: 8px 18px; flex-wrap: wrap; }

.st-key-auth_card {
    background: #ffffff;
    border: 1px solid var(--border, #e4e7ee);
    border-radius: 22px;
    padding: 34px 34px 26px;
    box-shadow: 0 18px 50px -30px rgba(15, 23, 42, 0.35);
}
.rai-auth-head h2 { font-size: 26px; margin: 0 0 6px; color: #101828; letter-spacing: -0.01em; }
.rai-auth-head p { color: #667085; margin: 0 0 6px; font-size: 14.5px; }
.rai-auth-or { display: flex; align-items: center; gap: 12px; color: #98a2b3; font-size: 12.5px; margin: 6px 0 2px; }
.rai-auth-or::before, .rai-auth-or::after { content: ""; flex: 1; height: 1px; background: #e4e7ee; }
.rai-auth-note { font-size: 12.5px; color: #667085; line-height: 1.5; margin-top: 6px; }
.st-key-auth_card [data-testid="stForm"] { border: 0; padding: 0; }
.st-key-auth_google button {
    background: #fff !important; color: #1f2937 !important; border: 1px solid #d0d5dd !important;
    min-height: 46px; box-shadow: 0 1px 2px rgba(16,24,40,.06) !important;
}
.st-key-auth_google button p { font-weight: 600; }
.st-key-auth_google button::before {
    content: ""; width: 20px; height: 20px; margin-right: 10px; flex: none;
    background: url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0naHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmcnIHZpZXdCb3g9JzAgMCA0OCA0OCc+PHBhdGggZmlsbD0nI0ZGQzEwNycgZD0nTTQzLjYgMjAuNUg0MlYyMEgyNHY4aDExLjNDMzMuNyAzMi43IDI5LjIgMzYgMjQgMzZjLTYuNiAwLTEyLTUuNC0xMi0xMnM1LjQtMTIgMTItMTJjMy4xIDAgNS44IDEuMiA3LjkgMy4xbDUuNy01LjdDMzQgNi4xIDI5LjMgNCAyNCA0IDEyLjkgNCA0IDEyLjkgNCAyNHM4LjkgMjAgMjAgMjAgMjAtOC45IDIwLTIwYzAtMS4zLS4xLTIuNC0uNC0zLjV6Jy8+PHBhdGggZmlsbD0nI0ZGM0QwMCcgZD0nTTYuMyAxNC43bDYuNiA0LjhDMTQuNyAxNS4xIDE5IDEyIDI0IDEyYzMuMSAwIDUuOCAxLjIgNy45IDMuMWw1LjctNS43QzM0IDYuMSAyOS4zIDQgMjQgNCAxNi4zIDQgOS43IDguMyA2LjMgMTQuN3onLz48cGF0aCBmaWxsPScjNENBRjUwJyBkPSdNMjQgNDRjNS4yIDAgOS45LTIgMTMuNC01LjJsLTYuMi01LjJDMjkuMiAzNS4xIDI2LjcgMzYgMjQgMzZjLTUuMiAwLTkuNi0zLjMtMTEuMy03LjlsLTYuNSA1QzkuNSAzOS42IDE2LjIgNDQgMjQgNDR6Jy8+PHBhdGggZmlsbD0nIzE5NzZEMicgZD0nTTQzLjYgMjAuNUg0MlYyMEgyNHY4aDExLjNjLS44IDIuMi0yLjIgNC4yLTQuMSA1LjZsNi4yIDUuMkMzNyAzOS4yIDQ0IDM0IDQ0IDI0YzAtMS4zLS4xLTIuNC0uNC0zLjV6Jy8+PC9zdmc+") center / contain no-repeat;
}
.st-key-auth_google button:hover { border-color: #98a2b3 !important; background: #f9fafb !important; }

@media (max-width: 900px) {
    .rai-auth-brand { min-height: 0; padding: 28px 24px; }
    .rai-auth-title { font-size: 27px; margin-top: 26px; }
    .rai-auth-features { display: none; }
    .st-key-auth_card { padding: 24px 18px 18px; }
}
</style>
"""


def _brand_panel():

    features = "".join(
        f'<div class="rai-auth-feature"><i>{icon}</i><div><b>{title}</b><span>{text}</span></div></div>'
        for icon, title, text in FEATURES
    )

    st.html(
        f"""
        <div class="rai-auth-brand">
            <div class="rai-auth-logo"><i>R</i><div>Resume<span>AI</span></div></div>
            <div class="rai-auth-title">Build a job-winning resume in minutes, not hours.</div>
            <div class="rai-auth-sub">Create ATS-friendly resumes and tailored cover letters, check them like a
            recruiter would, and keep your whole job search in one secure place.</div>
            <div class="rai-auth-features">{features}</div>
            <div class="rai-auth-trust"><span>🔒 Encrypted passwords</span><span>👤 Private workspace</span>
            <span>🚫 Nothing invented</span></div>
        </div>
        """
    )


def _handle_login(email, password):

    wait = auth_service.lockout_remaining(st.session_state)

    if wait:
        st.error(f"Too many attempts. Please wait {wait} seconds and try again.")
        return

    try:
        user = auth_service.log_in(email, password)

    except AuthError as error:
        auth_service.record_failed_attempt(st.session_state)
        st.error(str(error))
        return

    except StorageError as error:
        st.error(str(error))
        return

    _start_session(user)
    st.rerun()


def _handle_signup(name, email, password, confirm, agreed):

    if not agreed:
        st.error("Please confirm that you agree to the terms below to create an account.")
        return

    try:
        user = auth_service.sign_up(name, email, password, confirm)

    except (AuthError, StorageError) as error:
        st.error(str(error))
        return

    _start_session(user)
    st.rerun()


def _google_button():

    if not google_login_configured():
        return

    st.button(
        "Continue with Google",
        key="auth_google",
        width="stretch",
        on_click=st.login,
        args=("google",),
    )
    st.html('<div class="rai-auth-or">or use your email</div>')


def _login_form():

    with st.form("login_form", border=False):
        email = st.text_input("Email address", placeholder="you@example.com", key="login_email", autocomplete="username")
        password = st.text_input("Password", type="password", placeholder="Your password", key="login_password",
                                 autocomplete="current-password")
        submitted = st.form_submit_button("Log in", type="primary", use_container_width=True)

    if submitted:
        _handle_login(email, password)

    st.html(
        '<div class="rai-auth-note">Forgot your password? Contact the ResumeAI team and they will '
        'reset it for you. New here? Choose <b>Create account</b> above.</div>'
    )


def _signup_form():

    with st.form("signup_form", border=False):
        name = st.text_input("Full name", placeholder="Your full name", key="signup_name", autocomplete="name")
        email = st.text_input("Email address", placeholder="you@example.com", key="signup_email", autocomplete="username")

        col1, col2 = st.columns(2)
        with col1:
            password = st.text_input("Password", type="password", key="signup_password", autocomplete="new-password")
        with col2:
            confirm = st.text_input("Confirm password", type="password", key="signup_confirm", autocomplete="new-password")

        st.caption(f"At least {auth_service.MIN_PASSWORD_LENGTH} characters, with a letter and a number.")

        agreed = st.checkbox(
            "I understand that my profile and documents are saved to my account, and that AI "
            "features send my text to the AI provider for processing.",
            key="signup_agree",
        )

        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if submitted:
        _handle_signup(name, email, password, confirm, agreed)


def render_login_page():

    st.html(LOGIN_CSS)

    notice = st.session_state.pop("login_notice", None)

    left, right = st.columns([1.05, 1], gap="large", vertical_alignment="center")

    with left:
        _brand_panel()

    with right, st.container(key="auth_card"):

        if notice:
            st.success(notice)

        mode = st.segmented_control(
            "Account",
            ["Log in", "Create account"],
            default="Log in",
            key="auth_mode",
            label_visibility="collapsed",
            width="stretch",
        ) or "Log in"

        if mode == "Log in":
            st.html(
                '<div class="rai-auth-head"><h2>Welcome back</h2>'
                '<p>Log in to continue building your resume.</p></div>'
            )
        else:
            st.html(
                '<div class="rai-auth-head"><h2>Create your free account</h2>'
                '<p>Your work is saved securely and only you can see it.</p></div>'
            )

        _google_button()

        if mode == "Log in":
            _login_form()
        else:
            _signup_form()

        storage = "a secure cloud database" if get_storage_settings().uses_supabase else "this computer"
        st.html(
            f'<div class="rai-auth-note" style="margin-top:14px;">🔒 Passwords are stored only as encrypted hashes. '
            f'Your saved work is kept in {storage} and is visible only to you. '
            f'<a href="?page=privacy" target="_self">Privacy Policy</a></div>'
        )
