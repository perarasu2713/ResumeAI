"""
Shared test setup.

The optional Groq backup is switched OFF and network calls to Groq
are blocked in every test, so a real GROQ_API_KEY in a developer's
.env can never be used by the offline test suite. Tests that cover
the backup switch it on explicitly with a fake connection.
"""

import pytest
from streamlit.testing.v1 import AppTest

from config.settings import GroqSettings
from services import groq_service, storage_service


DISABLED = GroqSettings(api_key="", model="test-model", max_output_tokens=4096, timeout_seconds=25)


@pytest.fixture(autouse=True)
def _groq_backup_off(monkeypatch, request):

    if "live" in request.keywords:
        return

    monkeypatch.setattr(groq_service, "get_groq_settings", lambda: DISABLED)
    monkeypatch.setattr("config.settings.get_groq_settings", lambda: DISABLED)

    def blocked(*args, **kwargs):
        raise AssertionError("Tests must not call the real Groq API.")

    monkeypatch.setattr(groq_service, "_post", blocked)
    monkeypatch.setattr(groq_service, "_get", blocked)


TEST_USER = {"provider": "password", "email": "tester@example.com", "name": "Test User"}


@pytest.fixture(autouse=True)
def _isolated_accounts(monkeypatch, tmp_path, request):
    """
    Every test uses its own throw-away SQLite database and never the
    developer's Supabase project or local data folder.

    App tests start logged in as a test user, unless marked
    login_page, so the existing page tests keep testing the pages.
    """

    if "live" in request.keywords:
        return

    monkeypatch.setenv("RESUMEAI_DB_PATH", str(tmp_path / "accounts.db"))
    monkeypatch.setenv("SUPABASE_URL", "")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "")
    storage_service.reset_store()

    if "login_page" not in request.keywords:
        original = AppTest.from_file.__func__

        def logged_in(cls, *args, **kwargs):
            app = original(cls, *args, **kwargs)
            app.session_state["auth_user"] = dict(TEST_USER)
            return app

        monkeypatch.setattr(AppTest, "from_file", classmethod(logged_in))

    yield

    storage_service.reset_store()
