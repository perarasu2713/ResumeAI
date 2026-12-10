"""
Offline tests for the Gemini service.

A fake client replaces the real Google client, so these tests
need no internet, no API key and use no quota.
"""

from types import SimpleNamespace

import pytest
from google.genai import errors

from services import gemini_service
from services.ai_errors import AIServiceError


def _response(text="Generated text", finish_reason="STOP"):

    candidate = SimpleNamespace(finish_reason=finish_reason)

    return SimpleNamespace(text=text, candidates=[candidate])


def _api_error(code, message="test error"):

    return errors.APIError(
        code,
        {"error": {"code": code, "message": message, "status": "ERROR"}},
    )


class FakeClient:
    """Plays back a scripted result for each model name."""

    calls = []
    configs = []
    script = {}

    def __init__(self, api_key, http_options=None):
        self.models = self
        FakeClient.http_options = http_options

    def generate_content(self, model, contents, config):

        FakeClient.calls.append(model)

        FakeClient.configs.append(config)

        result = FakeClient.script[model]

        if isinstance(result, list):
            result = result.pop(0)

        if isinstance(result, Exception):
            raise result

        return result

    def close(self):
        pass


@pytest.fixture
def fake_gemini(monkeypatch):
    return install_fake_gemini(monkeypatch)


def install_fake_gemini(monkeypatch):
    """Replace the Gemini client with FakeClient (shared with other test files)."""

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "primary-model")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "fallback-model")

    FakeClient.calls = []
    FakeClient.configs = []
    FakeClient.script = {}

    monkeypatch.delenv("GEMINI_EXTRA_MODELS", raising=False)
    monkeypatch.delenv("GEMINI_RETRY_ROUNDS", raising=False)
    monkeypatch.delenv("GEMINI_TIME_BUDGET_SECONDS", raising=False)
    monkeypatch.delenv("GEMINI_THINKING_LEVEL", raising=False)

    monkeypatch.setattr(gemini_service.genai, "Client", FakeClient)

    FakeClient.sleeps = []
    monkeypatch.setattr(gemini_service, "_sleep", FakeClient.sleeps.append)

    return FakeClient


def test_primary_model_success(fake_gemini):

    fake_gemini.script = {"primary-model": _response("  Hello  ")}

    assert gemini_service.generate_text("Say hello") == "Hello"
    assert fake_gemini.calls == ["primary-model"]


def test_empty_prompt_is_rejected(fake_gemini):

    with pytest.raises(ValueError):
        gemini_service.generate_text("   ")


@pytest.mark.parametrize("code", [429, 503, 500, 404])
def test_fallback_on_temporary_errors(fake_gemini, code):

    fake_gemini.script = {
        "primary-model": _api_error(code),
        "fallback-model": _response("From fallback"),
    }

    assert gemini_service.generate_text("Prompt") == "From fallback"
    assert fake_gemini.calls == ["primary-model", "fallback-model"]


@pytest.mark.parametrize("code", [400, 401, 403])
def test_no_fallback_for_request_or_auth_errors(fake_gemini, code):

    fake_gemini.script = {"primary-model": _api_error(code)}

    with pytest.raises(errors.APIError):
        gemini_service.generate_text("Prompt")

    assert fake_gemini.calls == ["primary-model"]


def test_both_models_fail_raises_fallback_error(fake_gemini):

    fake_gemini.script = {
        "primary-model": _api_error(503),
        "fallback-model": _api_error(429),
    }

    with pytest.raises(AIServiceError, match="overloaded"):
        gemini_service.generate_text("Prompt")

    # The quota-limited fallback is not asked again in later rounds.
    assert fake_gemini.calls.count("fallback-model") == 1


def test_truncated_response_is_detected(fake_gemini):

    fake_gemini.script = {
        "primary-model": _response("Half a resu", "MAX_TOKENS")
    }

    with pytest.raises(AIServiceError, match="cut off"):
        gemini_service.generate_text("Prompt")


def test_blocked_response_is_detected(fake_gemini):

    fake_gemini.script = {"primary-model": _response("", "SAFETY")}

    with pytest.raises(AIServiceError, match="declined"):
        gemini_service.generate_text("Prompt")


def test_empty_response_is_detected(fake_gemini):

    fake_gemini.script = {"primary-model": _response("")}

    with pytest.raises(AIServiceError, match="empty"):
        gemini_service.generate_text("Prompt")


def test_missing_api_key_stops_before_calling_gemini(fake_gemini, monkeypatch):

    from config import settings

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "_read_streamlit_secret", lambda name: "")

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        gemini_service.generate_text("Prompt")

    assert fake_gemini.calls == []


def test_thinking_level_is_sent_to_gemini(fake_gemini, monkeypatch):

    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "low")
    fake_gemini.script = {"primary-model": _response("ok")}

    gemini_service.generate_text("Prompt")

    assert fake_gemini.configs[0].thinking_config.thinking_level.value == "LOW"


def test_model_rejecting_thinking_is_retried_without_it(fake_gemini, monkeypatch):

    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "low")
    fake_gemini.script = {
        "primary-model": [
            _api_error(400, "thinking_level is not supported for this model"),
            _response("Worked"),
        ],
    }

    assert gemini_service.generate_text("Prompt") == "Worked"
    assert fake_gemini.calls == ["primary-model", "primary-model"]
    assert fake_gemini.configs[1].thinking_config is None


def test_thinking_can_be_disabled(fake_gemini, monkeypatch):

    monkeypatch.setenv("GEMINI_THINKING_LEVEL", "none")
    fake_gemini.script = {"primary-model": _response("ok")}

    gemini_service.generate_text("Prompt")

    assert fake_gemini.configs[0].thinking_config is None


# ---------------- resilience: retry rounds and extra models ----------------

def test_busy_models_recover_in_a_later_round(fake_gemini):

    fake_gemini.script = {
        "primary-model": [_api_error(503), _response("Recovered")],
        "fallback-model": _api_error(503),
    }

    assert gemini_service.generate_text("Prompt") == "Recovered"
    assert fake_gemini.calls == ["primary-model", "fallback-model", "primary-model"]
    assert len(fake_gemini.sleeps) == 1 and 1 <= fake_gemini.sleeps[0] <= 1.5


def test_extra_models_are_tried_before_waiting(fake_gemini, monkeypatch):

    monkeypatch.setenv("GEMINI_EXTRA_MODELS", "extra-a, extra-b, primary-model")
    fake_gemini.script = {
        "primary-model": _api_error(503),
        "fallback-model": _api_error(503),
        "extra-a": _api_error(500),
        "extra-b": _response("From extra"),
    }

    assert gemini_service.generate_text("Prompt") == "From extra"
    assert fake_gemini.calls == ["primary-model", "fallback-model", "extra-a", "extra-b"]
    assert fake_gemini.sleeps == []


def test_overload_everywhere_gives_clear_message_after_all_rounds(fake_gemini):

    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _api_error(503)}

    with pytest.raises(AIServiceError, match="overloaded") as raised:
        gemini_service.generate_text("Prompt")

    assert len(fake_gemini.calls) == 6
    assert len(fake_gemini.sleeps) == 2
    assert "6 attempts" in raised.value.user_message


def test_missing_model_is_skipped_in_later_rounds(fake_gemini):

    fake_gemini.script = {
        "primary-model": _api_error(404),
        "fallback-model": [_api_error(503), _response("ok")],
    }

    assert gemini_service.generate_text("Prompt") == "ok"
    assert fake_gemini.calls == ["primary-model", "fallback-model", "fallback-model"]


def test_network_errors_are_retried(fake_gemini):

    class ConnectError(Exception):
        pass

    fake_gemini.script = {
        "primary-model": [ConnectError("connection reset"), _response("ok")],
        "fallback-model": ConnectError("connection reset"),
    }

    assert gemini_service.generate_text("Prompt") == "ok"


def test_retry_rounds_setting_is_respected(fake_gemini, monkeypatch):

    monkeypatch.setenv("GEMINI_RETRY_ROUNDS", "1")
    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _api_error(503)}

    with pytest.raises(AIServiceError):
        gemini_service.generate_text("Prompt")

    assert len(fake_gemini.calls) == 2 and fake_gemini.sleeps == []


def test_request_timeout_is_configured(fake_gemini):

    fake_gemini.script = {"primary-model": _response("ok")}
    gemini_service.generate_text("Prompt")

    assert fake_gemini.http_options.timeout == 25_000


def test_no_new_attempt_after_time_budget(fake_gemini, monkeypatch):

    clock = iter([0, 20, 20, 20, 20, 20])
    monkeypatch.setattr(gemini_service, "_now", lambda: next(clock))
    fake_gemini.script = {"primary-model": _api_error(503), "fallback-model": _response("late")}

    with pytest.raises(AIServiceError, match="overloaded"):
        gemini_service.generate_text("Prompt")

    assert fake_gemini.calls == ["primary-model"]


def test_default_thinking_is_minimal_for_speed(fake_gemini):

    fake_gemini.script = {"primary-model": _response("ok")}
    gemini_service.generate_text("Prompt")

    assert fake_gemini.configs[0].thinking_config.thinking_level.value == "MINIMAL"


def test_quota_errors_do_not_waste_more_requests(fake_gemini):

    fake_gemini.script = {"primary-model": _api_error(429), "fallback-model": _api_error(429)}

    with pytest.raises(AIServiceError):
        gemini_service.generate_text("Prompt")

    assert fake_gemini.calls == ["primary-model", "fallback-model"]
    assert fake_gemini.sleeps == []


def test_quota_message_explains_daily_and_minute_limits():

    daily = _api_error(429, "Quota exceeded for metric generate_content_free_tier_requests, limit: GenerateRequestsPerDayPerProjectPerModel")
    minute = _api_error(429, "Quota exceeded. Please retry in 23.5s.")

    assert "1:30 PM India time" in gemini_service.quota_message(daily)
    assert "about 24 seconds" in gemini_service.quota_message(minute)
