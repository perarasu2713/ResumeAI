"""
Check every configured Gemini model, and the optional Groq backup:
does it answer, how fast, and if not, the exact error. Run from the project folder (venv active):

    python scripts/check_gemini.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

from config.settings import get_gemini_settings, validate_settings  # noqa: E402
from services.gemini_service import _generate_with_model  # noqa: E402


def main():

    validate_settings()
    settings = get_gemini_settings()

    print(f"Thinking level: {settings.thinking_level} | timeout: {settings.timeout_seconds}s "
          f"| time budget: {settings.time_budget_seconds}s\n")

    client = genai.Client(
        api_key=settings.api_key,
        http_options=types.HttpOptions(timeout=settings.timeout_seconds * 1000),
    )

    for model in settings.model_chain:
        start = time.monotonic()

        try:
            text = _generate_with_model(
                client, model, "Reply with one word: OK", None, 256, settings.thinking_level
            )
            result = f"OK      reply={text[:20]!r}"
        except Exception as error:
            code = getattr(error, "code", None) or type(error).__name__
            result = f"FAILED  {code}: {str(error)[:160]}"

        print(f"{model:<32} {time.monotonic() - start:5.1f}s  {result}")

    _check_groq()


def _check_groq():
    """Check the optional Groq backup, if a GROQ_API_KEY is configured."""

    from services import groq_service

    print()

    if not groq_service.is_enabled():
        print("Groq backup: OFF (no GROQ_API_KEY). The app uses Gemini only.")
        return

    settings = groq_service.get_groq_settings()

    try:
        models = groq_service.list_models()
        found = "available" if settings.model in models else "NOT FOUND - set GROQ_MODEL to one of the models below"
        print(f"Groq backup: ON  model {settings.model}: {found}")
        if settings.model not in models:
            print("  " + ", ".join(m for m in models if "whisper" not in m and "guard" not in m))
            return
    except Exception as error:
        print(f"Groq backup: FAILED to list models: {error}")
        return

    start = time.monotonic()

    try:
        text = groq_service.generate_with_groq("Reply with one word: OK")
        result = f"OK      reply={text[:20]!r}"
    except Exception as error:
        result = f"FAILED  {getattr(error, 'code', type(error).__name__)}: {str(error)[:160]}"

    print(f"{settings.model + ' (Groq)':<32} {time.monotonic() - start:5.1f}s  {result}")


if __name__ == "__main__":
    main()
