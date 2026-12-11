"""Tests for accounts: hashing, sign-up, log-in, saved work and the login gate."""

import json

import pytest
from streamlit.testing.v1 import AppTest

from services import auth_service, storage_service, workspace_service
from services.auth_service import AccountUser, AuthError
from services.storage_service import SQLiteStore, SupabaseStore, StorageError


@pytest.fixture
def store(tmp_path):
    return SQLiteStore(tmp_path / "test.db")


# ---------------------------------------------------------------- hashing

def test_password_is_hashed_and_salted():
    first = auth_service.hash_password("Secret123")
    second = auth_service.hash_password("Secret123")

    assert "Secret123" not in first
    assert first.startswith("scrypt$")
    assert first != second  # different salt every time
    assert auth_service.verify_password("Secret123", first)
    assert not auth_service.verify_password("secret123", first)


def test_verify_rejects_malformed_hashes():
    assert not auth_service.verify_password("x", "")
    assert not auth_service.verify_password("x", "md5$abc")
    assert not auth_service.verify_password("x", "scrypt$1$2$3$!!$!!")


@pytest.mark.parametrize("password, ok", [
    ("short1", False), ("onlyletters", False), ("12345678", False), ("Good1234", True),
])
def test_password_rules(password, ok):
    assert (auth_service.password_problems(password) == []) is ok


# ---------------------------------------------------------------- sign-up / log-in

def test_sign_up_then_log_in(store):
    user = auth_service.sign_up("  Jane   Doe ", "Jane@Example.com ", "Strong123", "Strong123", store=store)

    assert user == AccountUser("password", "jane@example.com", "Jane Doe")
    assert store.get_user("jane@example.com")["password_hash"].startswith("scrypt$")

    logged_in = auth_service.log_in("JANE@example.com", "Strong123", store=store)
    assert logged_in.email == "jane@example.com"
    assert store.get_user("jane@example.com")["last_login"]


def test_duplicate_email_is_refused(store):
    auth_service.sign_up("Jane", "jane@example.com", "Strong123", "Strong123", store=store)

    with pytest.raises(AuthError, match="already exists"):
        auth_service.sign_up("Other", "jane@example.com", "Strong456", "Strong456", store=store)


@pytest.mark.parametrize("name, email, pw, confirm, message", [
    ("", "a@b.com", "Strong123", "Strong123", "full name"),
    ("A", "not-an-email", "Strong123", "Strong123", "valid email"),
    ("A", "a@b.com", "weak", "weak", "password needs"),
    ("A", "a@b.com", "Strong123", "Strong124", "do not match"),
])
def test_sign_up_validation(store, name, email, pw, confirm, message):
    with pytest.raises(AuthError, match=message):
        auth_service.sign_up(name, email, pw, confirm, store=store)


def test_wrong_password_and_unknown_email_give_the_same_message(store):
    auth_service.sign_up("Jane", "jane@example.com", "Strong123", "Strong123", store=store)

    with pytest.raises(AuthError) as wrong:
        auth_service.log_in("jane@example.com", "Wrong123", store=store)
    with pytest.raises(AuthError) as unknown:
        auth_service.log_in("nobody@example.com", "Strong123", store=store)

    assert str(wrong.value) == str(unknown.value) == auth_service.GENERIC_LOGIN_ERROR


def test_change_password(store):
    user = auth_service.sign_up("Jane", "jane@example.com", "Strong123", "Strong123", store=store)

    with pytest.raises(AuthError, match="current password"):
        auth_service.change_password(user, "Nope1234", "Newer123", "Newer123", store=store)

    auth_service.change_password(user, "Strong123", "Newer123", "Newer123", store=store)

    assert auth_service.log_in("jane@example.com", "Newer123", store=store)
    with pytest.raises(AuthError):
        auth_service.log_in("jane@example.com", "Strong123", store=store)


def test_lockout_after_repeated_failures():
    state = {}

    for _ in range(auth_service.MAX_FAILED_ATTEMPTS):
        assert auth_service.lockout_remaining(state, now=1000) == 0
        auth_service.record_failed_attempt(state, now=1000)

    assert auth_service.lockout_remaining(state, now=1001) > 0
    assert auth_service.lockout_remaining(state, now=1000 + auth_service.LOCKOUT_SECONDS + 1) == 0


def test_password_and_google_accounts_never_share_work():
    password_user = AccountUser("password", "jane@gmail.com", "Jane")
    google_user = AccountUser("google", "jane@gmail.com", "Jane")

    assert password_user.key != google_user.key


def test_delete_account_removes_user_and_work(store):
    user = auth_service.sign_up("Jane", "jane@example.com", "Strong123", "Strong123", store=store)
    store.save_workspace(user.key, {"user_profile": {"full_name": "Jane"}})

    auth_service.delete_account(user, store=store)

    assert store.get_user("jane@example.com") is None
    assert store.load_workspace(user.key) is None


# ---------------------------------------------------------------- saved work

def test_workspace_round_trip_keeps_work_and_skips_temporary_state(store):
    user = AccountUser("password", "jane@example.com", "Jane")
    state = {}
    workspace_service.load_into(state, user, store=store)  # nothing saved yet

    state.update({
        "user_profile": {"full_name": "Jane", "projects": [{"id": "p1"}]},
        "generated_resume": "# Jane",
        "tracked_jobs": [{"company": "Acme", "status": "Applied"}],
        "interview_feedback": {0: {"score": 7}, 3: {"score": 9}},
        "pf_flash": "temporary message",
        "ai_request_count": 4,
    })

    assert workspace_service.save_if_changed(state, user, store=store)
    assert not workspace_service.save_if_changed(state, user, store=store)  # unchanged

    saved = store.load_workspace(user.key)
    assert "pf_flash" not in saved and "ai_request_count" not in saved

    fresh = {}
    assert workspace_service.load_into(fresh, user, store=store)
    assert fresh["user_profile"]["full_name"] == "Jane"
    assert fresh["tracked_jobs"][0]["company"] == "Acme"
    assert fresh["interview_feedback"] == {0: {"score": 7}, 3: {"score": 9}}


def test_unserialisable_values_are_skipped_not_fatal():
    data = workspace_service.snapshot({"generated_resume": "ok", "user_profile": {"bad": object()}})

    assert data["generated_resume"] == "ok"
    assert "user_profile" not in data


def test_failed_save_is_reported_and_retried():

    class BrokenStore:
        def save_workspace(self, key, data):
            raise StorageError("down")

    state = {"generated_resume": "x"}
    user = AccountUser("password", "a@b.com", "A")

    assert not workspace_service.save_if_changed(state, user, store=BrokenStore())
    assert state["_workspace_save_failed"] is True


# ---------------------------------------------------------------- Supabase client

class FakeResponse:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self.text = json.dumps(payload) if payload is not None else ""

    def json(self):
        return json.loads(self.text)


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        return self.responses.pop(0)


def test_supabase_new_secret_key_goes_only_in_apikey_header():
    http = FakeSession([FakeResponse(200, [])])
    store = SupabaseStore("https://demo.supabase.co/", "sb_secret_example", session=http)

    assert store.get_user("a@b.com") is None

    method, url, kwargs = http.calls[0]
    assert url == "https://demo.supabase.co/rest/v1/app_users"
    assert kwargs["headers"]["apikey"] == "sb_secret_example"
    assert "Authorization" not in kwargs["headers"]
    assert kwargs["params"]["email"] == "eq.a@b.com"


def test_supabase_legacy_jwt_key_also_sent_as_bearer():
    store = SupabaseStore("https://demo.supabase.co", "eyJhbGciOi.example", session=FakeSession([]))
    assert store.headers["Authorization"] == "Bearer eyJhbGciOi.example"


def test_supabase_upsert_and_load_workspace():
    http = FakeSession([FakeResponse(201), FakeResponse(200, [{"data": {"generated_resume": "x"}}])])
    store = SupabaseStore("https://demo.supabase.co", "sb_secret_example", session=http)

    store.save_workspace("password:a@b.com", {"generated_resume": "x"})
    assert store.load_workspace("password:a@b.com") == {"generated_resume": "x"}

    method, _, kwargs = http.calls[0]
    assert method == "POST"
    assert kwargs["params"] == {"on_conflict": "user_key"}
    assert "merge-duplicates" in kwargs["headers"]["Prefer"]


def test_supabase_duplicate_sign_up_and_errors():
    http = FakeSession([FakeResponse(200, []), FakeResponse(409, {"message": "duplicate"})])
    store = SupabaseStore("https://demo.supabase.co", "sb_secret_example", session=http)
    assert store.create_user("a@b.com", "A", "hash") is False

    broken = SupabaseStore("https://demo.supabase.co", "sb_secret_example",
                           session=FakeSession([FakeResponse(500, {"message": "boom"})]))
    with pytest.raises(StorageError):
        broken.load_workspace("x")


def test_store_selection_follows_settings(monkeypatch, tmp_path):
    monkeypatch.setenv("RESUMEAI_DB_PATH", str(tmp_path / "x.db"))
    storage_service.reset_store()
    assert isinstance(storage_service.get_store(), SQLiteStore)

    monkeypatch.setenv("SUPABASE_URL", "https://demo.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_example")
    assert isinstance(storage_service.get_store(), SupabaseStore)


# ---------------------------------------------------------------- login gate (app)

@pytest.mark.login_page
def test_app_shows_login_page_and_hides_tools_when_logged_out():
    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    assert not app.exception
    texts = " ".join(element.proto.body for element in app.get("html"))
    assert "Welcome back" in texts
    assert len(app.sidebar.radio) == 0  # no navigation before log-in


@pytest.mark.login_page
def test_sign_up_log_out_and_log_in_restores_work():
    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["auth_mode"] = "Create account"
    app.run()

    app.text_input(key="signup_name").input("Priya Raman")
    app.text_input(key="signup_email").input("priya@example.com")
    app.text_input(key="signup_password").input("Resume2026")
    app.text_input(key="signup_confirm").input("Resume2026")
    app.checkbox(key="signup_agree").check()
    app.button[-1].click().run()  # Create account

    assert not app.exception
    assert app.session_state["auth_user"]["email"] == "priya@example.com"

    # Do some work: it is saved automatically at the end of the run.
    app.session_state["generated_resume"] = "# Priya Raman\nSaved resume"
    app.run()

    # A brand-new browser session logs in and finds the work again.
    later = AppTest.from_file("app.py", default_timeout=30)
    later.run()
    later.text_input(key="login_email").input("priya@example.com")
    later.text_input(key="login_password").input("Resume2026")
    later.button[-1].click().run()  # Log in

    assert not later.exception
    assert later.session_state["auth_user"]["name"] == "Priya Raman"
    assert later.session_state["generated_resume"].startswith("# Priya Raman")


@pytest.mark.login_page
def test_wrong_password_is_rejected_in_the_app():
    auth_service.sign_up("Jane", "jane@example.com", "Strong123", "Strong123")

    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()
    app.text_input(key="login_email").input("jane@example.com")
    app.text_input(key="login_password").input("Wrong1234")
    app.button[-1].click().run()

    assert not app.exception
    assert "auth_user" not in app.session_state
    assert any(auth_service.GENERIC_LOGIN_ERROR in e.value for e in app.error)


def test_each_user_sees_only_their_own_work(store):
    jane = AccountUser("password", "jane@example.com", "Jane")
    ravi = AccountUser("password", "ravi@example.com", "Ravi")

    store.save_workspace(jane.key, {"generated_resume": "# Jane"})
    store.save_workspace(ravi.key, {"generated_resume": "# Ravi"})

    jane_state, ravi_state = {}, {}
    workspace_service.load_into(jane_state, jane, store=store)
    workspace_service.load_into(ravi_state, ravi, store=store)

    assert jane_state["generated_resume"] == "# Jane"
    assert ravi_state["generated_resume"] == "# Ravi"


# ---------------------------------------------------------------- account settings page

def _sign_up_in_app(email="mahi@example.com", password="Resume2026"):
    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["auth_mode"] = "Create account"
    app.run()
    app.text_input(key="signup_name").input("Mahi Test")
    app.text_input(key="signup_email").input(email)
    app.text_input(key="signup_password").input(password)
    app.text_input(key="signup_confirm").input(password)
    app.checkbox(key="signup_agree").check()
    app.button[-1].click().run()
    assert app.session_state["auth_user"]["email"] == email
    return app


def _log_in_in_app(email, password):
    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()
    app.text_input(key="login_email").input(email)
    app.text_input(key="login_password").input(password)
    app.button[-1].click().run()
    return app


@pytest.mark.login_page
def test_change_password_on_settings_page_then_log_in_with_new_password():
    app = _sign_up_in_app()

    app.button(key="account_settings_btn").click().run()
    assert app.session_state["nav_page"] == "Account Settings"
    assert not app.exception

    app.text_input(key="cp_current").input("Resume2026")
    app.text_input(key="cp_new").input("NewPass2026")
    app.text_input(key="cp_confirm").input("NewPass2026")
    app.button(key="FormSubmitter:change_password_form-Update password").click().run()

    assert not app.exception
    assert any("Password updated" in s.value for s in app.success)
    assert app.text_input(key="cp_current").value == ""  # fields cleared after success

    # Log out from the sidebar, then log in again with the new password.
    app.button(key="account_logout").click().run()
    assert "auth_user" not in app.session_state

    good = _log_in_in_app("mahi@example.com", "NewPass2026")
    assert good.session_state["auth_user"]["email"] == "mahi@example.com"

    old = _log_in_in_app("mahi@example.com", "Resume2026")
    assert "auth_user" not in old.session_state


@pytest.mark.login_page
def test_failed_password_change_keeps_fields_and_shows_error():
    app = _sign_up_in_app("err@example.com")
    app.button(key="account_settings_btn").click().run()

    app.text_input(key="cp_current").input("Resume2026")
    app.text_input(key="cp_new").input("short")
    app.text_input(key="cp_confirm").input("short")
    app.button(key="FormSubmitter:change_password_form-Update password").click().run()

    assert any("needs" in e.value for e in app.error)
    assert app.text_input(key="cp_current").value == "Resume2026"  # not wiped on error
    assert auth_service.log_in("err@example.com", "Resume2026")  # unchanged


def test_settings_page_opens_and_navigation_returns_to_pages():
    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    app.button(key="account_settings_btn").click().run()
    assert not app.exception
    assert app.session_state["nav_page"] == "Account Settings"

    app.sidebar.radio[0].set_value("Dashboard").run()
    assert not app.exception
    assert app.session_state["nav_page"] == "Dashboard"


GOOGLE_SECRETS = {
    "auth": {
        "redirect_uri": "http://localhost:8501/oauth2callback",
        "cookie_secret": "x" * 64,
        "google": {
            "client_id": "123.apps.googleusercontent.com",
            "client_secret": "secret",
            "server_metadata_url": "https://accounts.google.com/.well-known/openid-configuration",
        },
    }
}


@pytest.mark.login_page
def test_google_button_shows_only_when_configured():
    plain = AppTest.from_file("app.py", default_timeout=30)
    plain.secrets["auth"] = {}  # ignore any real Google settings in .streamlit/secrets.toml
    plain.run()
    assert not [b for b in plain.button if b.label == "Continue with Google"]

    google = AppTest.from_file("app.py", default_timeout=30)
    for key, value in GOOGLE_SECRETS.items():
        google.secrets[key] = value
    google.run()

    assert not google.exception
    assert [b for b in google.button if b.label == "Continue with Google"]


def test_setup_script_replaces_only_the_auth_block():
    import importlib.util

    spec = importlib.util.spec_from_file_location("setup_google", "scripts/setup_google_login.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    text = 'GEMINI_API_KEY = "k"\n\n[auth]\nredirect_uri = "old"\n\n[auth.google]\nclient_id = "old"\n'
    kept = module.without_auth(text)

    assert 'GEMINI_API_KEY = "k"' in kept
    assert "[auth" not in kept and "old" not in kept


@pytest.mark.login_page
def test_privacy_policy_is_public():
    app = AppTest.from_file("app.py", default_timeout=30)
    app.query_params["page"] = "privacy"
    app.run()

    assert not app.exception
    page = " ".join(element.proto.body for element in app.get("html"))
    assert "Privacy Policy" in page and "Delete account" in page
    assert len(app.sidebar.radio) == 0  # no app pages without logging in
