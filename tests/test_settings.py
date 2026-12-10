"""Offline tests for configuration loading."""

import pytest

from config import settings


def test_reads_values_from_environment(monkeypatch):

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "model-a")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "model-b")

    result = settings.get_gemini_settings()

    assert result.api_key == "test-key"
    assert result.model == "model-a"
    assert result.fallback_model == "model-b"


def test_uses_default_models_when_not_configured(monkeypatch):

    monkeypatch.setenv("GEMINI_MODEL", "")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "")
    monkeypatch.setattr(settings, "_read_streamlit_secret", lambda name: "")

    result = settings.get_gemini_settings()

    assert result.model == settings.DEFAULT_GEMINI_MODEL
    assert result.fallback_model == settings.DEFAULT_GEMINI_FALLBACK_MODEL


def test_falls_back_to_streamlit_secrets(monkeypatch):

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(
        settings,
        "_read_streamlit_secret",
        lambda name: "secret-key" if name == "GEMINI_API_KEY" else "",
    )

    assert settings.get_gemini_settings().api_key == "secret-key"


def test_missing_api_key_raises_clear_error(monkeypatch):

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "_read_streamlit_secret", lambda name: "")

    with pytest.raises(ValueError, match="GEMINI_API_KEY is missing"):
        settings.validate_settings()


def test_invalid_max_tokens_uses_default(monkeypatch):

    monkeypatch.setenv("GEMINI_MAX_OUTPUT_TOKENS", "not-a-number")

    result = settings.get_gemini_settings()

    assert result.max_output_tokens == settings.DEFAULT_MAX_OUTPUT_TOKENS


def test_non_text_models_are_left_out_of_the_chain(monkeypatch):

    from config.settings import get_gemini_settings

    monkeypatch.setenv("GEMINI_MODEL", "main-flash")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "backup-flash")
    monkeypatch.setenv("GEMINI_EXTRA_MODELS", "gemini-3.1-flash-image, text-embedding-004, lite-flash")

    assert get_gemini_settings().model_chain == ["main-flash", "backup-flash", "lite-flash"]
