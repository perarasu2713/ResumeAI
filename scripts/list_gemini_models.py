"""
List the Gemini models your API key can use for text generation.

Usage (from the project folder, with the venv active):
    python scripts/list_gemini_models.py

Pick one or two "flash" or "flash-lite" models that are not already
your GEMINI_MODEL or GEMINI_FALLBACK_MODEL, and put them in
GEMINI_EXTRA_MODELS in your .env file.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai  # noqa: E402

from config.settings import get_gemini_settings, validate_settings  # noqa: E402


def main():

    validate_settings()
    settings = get_gemini_settings()
    client = genai.Client(api_key=settings.api_key)

    print("Models that support generateContent:\n")

    for model in client.models.list():
        actions = getattr(model, "supported_actions", None) or []

        if "generateContent" in actions:
            name = model.name.removeprefix("models/")
            mark = "  <- in use" if name in settings.model_chain else ""
            print(f"  {name}{mark}")

    print("\nCurrently tried in this order:", ", ".join(settings.model_chain))


if __name__ == "__main__":
    main()
