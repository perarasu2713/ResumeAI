"""
Gemini API integration for ResumeAI.

Responsibilities:
- Send prompts to the primary Gemini model.
- Switch to the fallback model for temporary failures
  (rate limits, overload, server errors, retired model).
- Detect incomplete or blocked responses instead of
  silently returning partial content.
"""

import logging
import random
import re
import time

from google import genai
from google.genai import types

from config.settings import get_gemini_settings, validate_settings
from services.ai_errors import AIServiceError
from services.usage_limiter import check_and_record
from services import groq_service


logger = logging.getLogger("resumeai")


# Errors where trying the fallback model can help.
FALLBACK_STATUS_CODES = {404, 429, 500, 502, 503, 504}

_BLOCKED_FINISH_REASONS = {
    "SAFETY",
    "RECITATION",
    "BLOCKLIST",
    "PROHIBITED_CONTENT",
    "SPII",
}


def _finish_reason(response):

    candidates = getattr(response, "candidates", None) or []

    if not candidates:
        return ""

    reason = getattr(candidates[0], "finish_reason", None)

    if reason is None:
        return ""

    return str(getattr(reason, "value", reason)).upper()


def _build_config(system_instruction, max_tokens, thinking_level):

    options = {
        "system_instruction": system_instruction,
        "max_output_tokens": max_tokens,
    }

    if thinking_level and thinking_level != "none":
        options["thinking_config"] = types.ThinkingConfig(
            thinking_level=thinking_level.upper()
        )

    return types.GenerateContentConfig(**options)


def _call_model(client, model, prompt, system_instruction, max_tokens, thinking_level):

    return client.models.generate_content(
        model=model,
        contents=prompt,
        config=_build_config(system_instruction, max_tokens, thinking_level),
    )


def _generate_with_model(client, model, prompt, system_instruction, max_tokens, thinking_level="none"):

    try:
        response = _call_model(
            client, model, prompt, system_instruction, max_tokens, thinking_level
        )

    except Exception as error:
        # Some models do not accept a thinking setting. Retry
        # once without it rather than failing the request.
        rejected_thinking = (
            getattr(error, "code", None) == 400
            and "thinking" in str(error).lower()
            and thinking_level not in ("", "none")
        )

        if rejected_thinking:
            logger.warning(
                "%s rejected thinking_level=%s. Retrying without it.",
                model,
                thinking_level,
            )
            response = _call_model(
                client, model, prompt, system_instruction, max_tokens, "none"
            )
        else:
            raise

    reason = _finish_reason(response)

    if reason == "MAX_TOKENS":
        raise AIServiceError(
            "The AI response was too long and was cut off. "
            "Please shorten your input and try again.",
            technical_detail=f"{model} finished with MAX_TOKENS",
        )

    if reason in _BLOCKED_FINISH_REASONS:
        raise AIServiceError(
            "The AI declined to generate this content. Please "
            "review your input and try again.",
            technical_detail=f"{model} finished with {reason}",
        )

    generated_text = response.text

    if not generated_text or not generated_text.strip():
        raise AIServiceError(
            "The AI returned an empty response. Please try again.",
            technical_detail=f"{model} returned empty text",
        )

    return generated_text.strip()


# Errors that are temporary: wait a moment, then try again.
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

# Seconds to wait before retry round 2, 3, 4, 5 (plus a little random jitter).
RETRY_DELAYS = [1, 2, 3, 4]


def quota_message(error):
    """
    Explain a 429 precisely: a per-minute limit clears by itself in
    seconds; a daily limit needs a wait until the reset (or a paid key).
    """

    text = str(error)

    if re.search(r"per ?day|PerDay|daily", text, flags=re.IGNORECASE):
        return (
            "Today's free Gemini limit for this API key is used up. It resets at "
            "1:30 PM India time (midnight Pacific). To keep working now, use an "
            "API key with billing enabled."
        )

    match = re.search(r"retry in ([0-9.]+)\s*s|retryDelay['\"]?:\s*['\"]?([0-9.]+)s", text)
    seconds = next((float(g) for g in (match.groups() if match else []) if g), None)
    wait = f"about {int(seconds) + 1} seconds" if seconds else "about a minute"

    return (
        f"Too many AI requests in the last minute for this free API key. Please wait {wait} "
        "and click again; your inputs are kept."
    )


_backup_notifier = None


def set_backup_notifier(callback):
    """
    Register a function called with a model label whenever the backup
    provider writes an answer, so the interface can say so honestly.
    """

    global _backup_notifier
    _backup_notifier = callback


def _notify_backup(label):

    if _backup_notifier is None:
        return

    try:
        _backup_notifier(label)
    except Exception as error:  # the answer matters more than the notice
        logger.warning("Backup notifier failed: %r", error)


def _now():
    """Separate function so tests can control the clock."""

    return time.monotonic()


def _sleep(seconds):
    """Separate function so tests can skip real waiting."""

    time.sleep(seconds)


def _is_network_error(error):
    """Connection drops and timeouts have no HTTP status but are temporary."""

    name = type(error).__name__.lower()
    text = str(error).lower()

    return (
        "timeout" in name
        or "connect" in name
        or "timed out" in text
        or "connection" in text
        or "remotedisconnected" in name
    )


def _can_try_again(error):

    code = getattr(error, "code", None)

    if isinstance(code, int):
        return code in FALLBACK_STATUS_CODES or code in RETRYABLE_STATUS_CODES

    return _is_network_error(error)


def generate_text(prompt, system_instruction=None):
    """
    Generate text, surviving temporary Gemini problems.

    Strategy (as used by production AI apps):
    1. Try every configured model in order: primary, fallback,
       then GEMINI_EXTRA_MODELS. A busy model is usually not the
       only one, so switching is the fastest recovery.
    2. If all are busy, wait (2s, then 5s, with jitter) and run
       another round, up to GEMINI_RETRY_ROUNDS rounds.
    3. A model that does not exist (404) is skipped in later rounds.
    4. Errors that retrying cannot fix (bad key, bad request,
       blocked or cut-off output) are raised immediately.
    """

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    validate_settings()

    # Per-session quota protection (no effect outside the web app).
    check_and_record()

    settings = get_gemini_settings()

    client = genai.Client(
        api_key=settings.api_key,
        http_options=types.HttpOptions(timeout=settings.timeout_seconds * 1000),
    )

    models = settings.model_chain
    last_error = None
    attempts = 0
    started = _now()
    failures = []

    def out_of_time():
        # Never start a new attempt after the time budget: the user
        # gets a clear message instead of an endless spinner.
        return last_error is not None and _now() - started >= settings.time_budget_seconds

    try:
        for round_number in range(settings.retry_rounds):

            if not models:
                break

            if out_of_time():
                break

            if round_number > 0:
                delay = RETRY_DELAYS[min(round_number - 1, len(RETRY_DELAYS) - 1)]
                delay += random.uniform(0, 0.5)
                logger.warning(
                    "All Gemini models busy. Waiting %.1fs before retry round %s of %s.",
                    delay, round_number + 1, settings.retry_rounds,
                )
                _sleep(delay)

            for model in list(models):

                if out_of_time():
                    break

                attempts += 1

                try:
                    logger.info("Gemini request: model=%s round=%s", model, round_number + 1)

                    return _generate_with_model(
                        client,
                        model,
                        prompt,
                        system_instruction,
                        settings.max_output_tokens,
                        settings.thinking_level,
                    )

                except AIServiceError:
                    raise

                except Exception as error:

                    if not _can_try_again(error):
                        raise

                    last_error = error
                    code = getattr(error, "code", None)
                    failures.append(f"{model}={code or type(error).__name__}")

                    logger.warning("Gemini model %s failed (%s): %s", model, code or type(error).__name__, error)

                    # 404: model does not exist. 429: this model's quota is
                    # used up, so retrying it would only waste more quota.
                    # Each model has its own quota, so the others still help.
                    if code in (404, 429):
                        models.remove(model)

        logger.error("Gemini gave no reply after %.0fs. Failures: %s", _now() - started, ", ".join(failures))

        last_code = getattr(last_error, "code", None)

        # Optional backup: when Gemini's quota is used up, or Gemini is still
        # overloaded after the retries, and a Groq key is configured, answer
        # with Groq instead of showing an error.
        quota_reached = last_code == 429 or any(item.endswith("=429") for item in failures)
        gemini_busy = last_code != 404 and last_error is not None

        if (quota_reached or gemini_busy) and groq_service.is_enabled():
            try:
                text = groq_service.generate_with_groq(prompt, system_instruction)
            except Exception as backup_error:
                logger.error("Backup provider failed: %r", backup_error)
                reason = quota_message(last_error) if quota_reached else (
                    "Google's Gemini AI is overloaded right now. Your inputs are kept: please try again in a minute."
                )
                raise AIServiceError(
                    reason + " The backup AI is also unavailable right now.",
                    technical_detail=f"Gemini: {last_error!r}; Groq: {backup_error!r}",
                ) from backup_error

            label = groq_service.model_label()
            logger.warning("Gemini %s. Answered by backup provider: %s",
                           "quota reached" if quota_reached else "overloaded", label)
            _notify_backup(label)
            return text

        if last_code == 429:
            raise AIServiceError(quota_message(last_error), technical_detail=repr(last_error)) from last_error

        # No valid model name: the 404 message tells the developer what to fix.
        if last_code == 404:
            raise last_error

        raise AIServiceError(
            "Google's Gemini AI is overloaded right now. ResumeAI retried "
            f"automatically ({attempts} attempts on {len(settings.model_chain)} models) "
            "without success. Your inputs are kept: please click the button again in a minute.",
            technical_detail=f"All retries failed. Last error: {last_error!r}",
        ) from last_error

    finally:
        close = getattr(client, "close", None)

        if callable(close):
            close()


def check_gemini_connection():
    """Send a tiny prompt to confirm the API key and model work."""

    return generate_text(
        prompt=(
            "Reply with exactly this sentence: "
            "ResumeAI Gemini integration is working successfully."
        ),
        system_instruction=(
            "You are a helpful AI assistant. "
            "Follow the user's instructions exactly."
        ),
    )
