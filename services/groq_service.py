"""
Optional backup AI provider: Groq (OpenAI-compatible API).

Used only when Gemini's quota is used up (HTTP 429) AND a
GROQ_API_KEY is configured. Without a key this module is never
called, and the app behaves exactly as before.

Uses the `requests` library, which is already installed with
google-genai, so no new dependency is needed.
"""

import logging

import requests

from config.settings import get_groq_settings
from services.ai_errors import AIServiceError


logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS_URL = "https://api.groq.com/openai/v1/models"

PROVIDER_LABEL = "Groq"


class GroqError(Exception):
    """An HTTP error from Groq. `code` holds the status, like Gemini's errors."""

    def __init__(self, code, message):
        super().__init__(f"Groq {code}: {message}")
        self.code = code


def _post(url, **kwargs):
    """Separate function so tests can replace the network call."""

    return requests.post(url, **kwargs)


def _get(url, **kwargs):
    return requests.get(url, **kwargs)


def request_body(model, messages, max_tokens):
    """
    Chat request for Groq. Reasoning models (gpt-oss, qwen) also spend
    output tokens on thinking, so their effort is kept low: faster
    answers that are not cut off.
    """

    body = {"model": model, "messages": messages, "temperature": 0.4, "max_tokens": max_tokens}

    if model.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"
    elif model.startswith("qwen/"):
        body["reasoning_effort"] = "none"

    return body


def is_enabled():
    return get_groq_settings().enabled


def model_label():
    return f"{get_groq_settings().model} on {PROVIDER_LABEL}"


def generate_with_groq(prompt, system_instruction=None):
    """
    Generate text with Groq. Raises AIServiceError for a cut-off or
    empty answer and GroqError (with .code) for HTTP errors.
    """

    settings = get_groq_settings()

    if not settings.enabled:
        raise AIServiceError("The backup AI provider is not configured.")

    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})

    try:
        response = _post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {settings.api_key}", "Content-Type": "application/json"},
            json=request_body(settings.model, messages, settings.max_output_tokens),
            timeout=settings.timeout_seconds,
        )
    except requests.RequestException as error:
        raise GroqError(503, f"connection problem: {type(error).__name__}") from error

    if response.status_code != 200:
        try:
            detail = response.json().get("error", {}).get("message", "")
        except ValueError:
            detail = response.text[:200]
        raise GroqError(response.status_code, detail or "request failed")

    try:
        choice = response.json()["choices"][0]
        text = (choice.get("message") or {}).get("content") or ""
        finish = choice.get("finish_reason")
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise AIServiceError("The backup AI returned an unexpected response. Please try again.") from error

    if finish == "length":
        raise AIServiceError(
            "The backup AI's answer was too long and was cut off. Please try again.",
            technical_detail="Groq finish_reason=length",
        )

    if not text.strip():
        raise AIServiceError("The backup AI returned an empty answer. Please try again.")

    return text.strip()


def list_models():
    """Model IDs available to the configured Groq key (for the check script)."""

    settings = get_groq_settings()
    response = _get(GROQ_MODELS_URL, headers={"Authorization": f"Bearer {settings.api_key}"}, timeout=20)

    if response.status_code != 200:
        raise GroqError(response.status_code, response.text[:200])

    return sorted(item["id"] for item in response.json().get("data", []))
