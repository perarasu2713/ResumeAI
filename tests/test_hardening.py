"""Tests for Milestone 7 safeguards: usage limits, crash guard, config banner."""

import pytest
from streamlit.testing.v1 import AppTest

from services import usage_limiter
from services.ai_errors import AIServiceError


# ---------- usage limiter ----------

def test_limiter_counts_requests_and_blocks_at_the_limit(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "3")
    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "0")
    state = {}

    for _ in range(3):
        usage_limiter.check_and_record(state)

    assert usage_limiter.remaining(state) == 0

    with pytest.raises(AIServiceError, match="all 3 AI requests"):
        usage_limiter.check_and_record(state)


def test_cooldown_blocks_rapid_repeat_requests(monkeypatch):

    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "3")
    state = {}

    usage_limiter.check_and_record(state, now=100.0)

    with pytest.raises(AIServiceError, match="wait a few seconds"):
        usage_limiter.check_and_record(state, now=101.0)

    usage_limiter.check_and_record(state, now=104.0)
    assert state[usage_limiter.COUNT_KEY] == 2


def test_zero_means_unlimited(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "0")
    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "0")
    state = {}

    for _ in range(100):
        usage_limiter.check_and_record(state)

    assert usage_limiter.remaining(state) is None


def test_invalid_settings_fall_back_to_defaults(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "lots")

    assert usage_limiter.session_limit() == usage_limiter.DEFAULT_SESSION_LIMIT


def test_no_limit_outside_streamlit():
    """Scripts and live tests are never blocked."""

    for _ in range(100):
        usage_limiter.check_and_record()


def test_blocked_request_never_reaches_gemini(monkeypatch):

    from services import gemini_service

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def blocked():
        raise AIServiceError("limit reached")

    called = []
    monkeypatch.setattr(gemini_service, "check_and_record", blocked)
    monkeypatch.setattr(gemini_service.genai, "Client", lambda api_key: called.append(1))

    with pytest.raises(AIServiceError):
        gemini_service.generate_text("prompt")

    assert called == []


# ---------- app-level safeguards ----------

def test_page_crash_shows_friendly_message(monkeypatch):

    import modules.dashboard

    def broken():
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(modules.dashboard, "render_dashboard", broken)

    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    assert not app.exception
    errors = " ".join(e.value for e in app.error)
    assert "Something went wrong on this page" in errors
    assert "secret internal detail" not in errors


def test_missing_api_key_shows_configuration_banner(monkeypatch):

    from config import settings

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "_read_streamlit_secret", lambda name: "")

    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    assert any("GEMINI_API_KEY" in w.value for w in app.warning)


def test_sidebar_shows_remaining_requests(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "40")

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state[usage_limiter.COUNT_KEY] = 5
    app.run()

    bodies = " ".join(element.proto.body for element in app.sidebar.get("html"))
    assert "<b>35</b> of 40" in bodies
