"""
Shared test setup.

The optional Groq backup is switched OFF and network calls to Groq
are blocked in every test, so a real GROQ_API_KEY in a developer's
.env can never be used by the offline test suite. Tests that cover
the backup switch it on explicitly with a fake connection.
"""

import pytest

from config.settings import GroqSettings
from services import groq_service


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
