"""Tests for the optional Groq backup provider (all offline, no real network)."""

import pytest
import requests

from config.settings import GroqSettings
from config.settings import get_groq_settings as _real_get_groq_settings
from services import gemini_service, groq_service
from services.ai_errors import AIServiceError, friendly_error_message
from tests.test_gemini_service import _api_error, _response, install_fake_gemini


ENABLED = GroqSettings(api_key="gsk_test", model="openai/gpt-oss-120b", max_output_tokens=4096, timeout_seconds=25)


class FakeResponse:

    def __init__(self, status=200, payload=None, text=""):
        self.status_code = status
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def _ok(text, finish="stop"):
    return FakeResponse(200, {"choices": [{"message": {"content": text}, "finish_reason": finish}]})


@pytest.fixture
def fake_gemini(monkeypatch):
    return install_fake_gemini(monkeypatch)


@pytest.fixture
def groq_on(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs)
        return groq_on.response

    monkeypatch.setattr(groq_service, "get_groq_settings", lambda: ENABLED)
    monkeypatch.setattr(groq_service, "_post", post)
    groq_on.response = _ok("Backup answer")
    groq_on.calls = calls
    return groq_on


# ---------------- settings ----------------

def test_backup_is_off_without_key(monkeypatch):
    from config import settings as config_settings
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.setattr(config_settings, "_read_streamlit_secret", lambda name: "")
    settings = _real_get_groq_settings()
    assert settings.enabled is False and settings.model == "openai/gpt-oss-120b"


def test_backup_settings_from_environment(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_abc")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("GROQ_MAX_TOKENS", "99999")
    settings = _real_get_groq_settings()
    assert settings.enabled and settings.model == "openai/gpt-oss-120b" and settings.max_output_tokens == 8192


# ---------------- groq_service ----------------

def test_generate_with_groq_sends_openai_style_request(groq_on):
    assert groq_service.generate_with_groq("Prompt", "System rules") == "Backup answer"
    sent = groq_on.calls[0]
    assert sent["headers"]["Authorization"] == "Bearer gsk_test"
    assert sent["json"]["model"] == "openai/gpt-oss-120b"
    assert sent["json"]["reasoning_effort"] == "low"
    assert sent["json"]["messages"] == [
        {"role": "system", "content": "System rules"}, {"role": "user", "content": "Prompt"},
    ]


def test_groq_http_errors_keep_status_code(groq_on):
    groq_on.response = FakeResponse(429, {"error": {"message": "Rate limit reached"}})
    with pytest.raises(groq_service.GroqError) as raised:
        groq_service.generate_with_groq("Prompt")
    assert raised.value.code == 429 and "Rate limit" in str(raised.value)
    assert "usage limit" in friendly_error_message(raised.value)


def test_groq_cut_off_and_empty_answers(groq_on):
    groq_on.response = _ok("partial", finish="length")
    with pytest.raises(AIServiceError, match="cut off"):
        groq_service.generate_with_groq("Prompt")

    groq_on.response = _ok("   ")
    with pytest.raises(AIServiceError, match="empty"):
        groq_service.generate_with_groq("Prompt")

    groq_on.response = FakeResponse(200, {"unexpected": True})
    with pytest.raises(AIServiceError, match="unexpected"):
        groq_service.generate_with_groq("Prompt")


def test_groq_connection_problem(groq_on, monkeypatch):
    def boom(url, **kwargs):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(groq_service, "_post", boom)
    with pytest.raises(groq_service.GroqError) as raised:
        groq_service.generate_with_groq("Prompt")
    assert raised.value.code == 503


def test_groq_disabled_never_calls_network():
    with pytest.raises(AIServiceError, match="not configured"):
        groq_service.generate_with_groq("Prompt")


# ---------------- fallback inside generate_text ----------------

def test_gemini_quota_falls_back_to_groq_and_notifies(fake_gemini, groq_on):
    notices = []
    gemini_service.set_backup_notifier(notices.append)
    try:
        fake_gemini.script = {"primary-model": _api_error(429), "fallback-model": _api_error(429)}
        assert gemini_service.generate_text("Prompt", "System") == "Backup answer"
        assert notices == ["openai/gpt-oss-120b on Groq"]
        assert len(groq_on.calls) == 1
    finally:
        gemini_service.set_backup_notifier(None)


def test_no_fallback_when_gemini_works(fake_gemini, groq_on):
    fake_gemini.script = {"primary-model": _ok_gemini()}
    assert gemini_service.generate_text("Prompt") == "Gemini answer"
    assert groq_on.calls == []


def test_overloaded_gemini_falls_back_to_groq(fake_gemini, groq_on):
    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _api_error(503)}
    assert gemini_service.generate_text("Prompt") == "Backup answer"
    assert len(groq_on.calls) == 1


def test_overload_without_backup_key_keeps_the_busy_message(fake_gemini):
    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _api_error(503)}
    with pytest.raises(AIServiceError, match="overloaded"):
        gemini_service.generate_text("Prompt")


def test_overload_and_backup_down_gives_clear_message(fake_gemini, groq_on):
    groq_on.response = FakeResponse(503, {"error": {"message": "busy"}})
    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _api_error(503)}
    with pytest.raises(AIServiceError, match="backup AI is also unavailable"):
        gemini_service.generate_text("Prompt")


def test_no_fallback_for_bad_request(fake_gemini, groq_on):
    from google.genai import errors
    fake_gemini.script = {"primary-model": _api_error(400)}
    with pytest.raises(errors.APIError):
        gemini_service.generate_text("Prompt")
    assert groq_on.calls == []


def test_backup_failure_gives_clear_message(fake_gemini, groq_on):
    groq_on.response = FakeResponse(429, {"error": {"message": "limit"}})
    fake_gemini.script = {"primary-model": _api_error(429), "fallback-model": _api_error(429)}
    with pytest.raises(AIServiceError, match="backup AI is also unavailable"):
        gemini_service.generate_text("Prompt")


def test_without_key_quota_error_is_unchanged(fake_gemini):
    fake_gemini.script = {"primary-model": _api_error(429), "fallback-model": _api_error(429)}
    with pytest.raises(AIServiceError, match="Too many AI requests") as raised:
        gemini_service.generate_text("Prompt")
    assert "backup" not in raised.value.user_message


def test_notifier_errors_never_break_the_answer(fake_gemini, groq_on):
    def broken(label):
        raise RuntimeError("ui problem")
    gemini_service.set_backup_notifier(broken)
    try:
        fake_gemini.script = {"primary-model": _api_error(429), "fallback-model": _api_error(429)}
        assert gemini_service.generate_text("Prompt") == "Backup answer"
    finally:
        gemini_service.set_backup_notifier(None)


def _ok_gemini():
    return _response("Gemini answer")


def test_privacy_text_mentions_groq_only_when_enabled(monkeypatch):
    from components import ui
    assert "Groq" not in ui.privacy_text()
    monkeypatch.setattr("config.settings.get_groq_settings", lambda: ENABLED)
    assert "Groq" in ui.privacy_text()


def test_reasoning_effort_only_for_reasoning_models():
    messages = [{"role": "user", "content": "Hi"}]
    assert groq_service.request_body("openai/gpt-oss-20b", messages, 100)["reasoning_effort"] == "low"
    assert groq_service.request_body("qwen/qwen3.8-27b", messages, 100)["reasoning_effort"] == "none"
    assert "reasoning_effort" not in groq_service.request_body("llama-3.1-8b-instant", messages, 100)
