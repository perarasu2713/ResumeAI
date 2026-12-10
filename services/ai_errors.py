"""
User-friendly error handling for AI features.

Every page uses friendly_error_message() so users see the
same clear message for the same problem, and technical
details never leak into the interface.
"""

import logging


logger = logging.getLogger("resumeai")


class AIServiceError(RuntimeError):
    """An AI failure with a message that is safe to show users."""

    def __init__(self, user_message, technical_detail=""):
        super().__init__(user_message)
        self.user_message = user_message
        self.technical_detail = technical_detail


_STATUS_MESSAGES = {
    400: (
        "The AI service rejected the request. If this keeps "
        "happening, the API key or model setting may be invalid."
    ),
    401: (
        "AI authentication failed. Please check that the Gemini "
        "API key is correct."
    ),
    403: (
        "This API key does not have permission to use the AI "
        "model. Please check the API key and project settings."
    ),
    404: (
        "The configured AI model was not found. Please check the "
        "GEMINI_MODEL setting."
    ),
    429: (
        "The Gemini usage limit for this API key has been reached. "
        "Please wait a minute and try again. Free-tier daily limits "
        "reset at midnight Pacific time; a paid API key removes this limit."
    ),
    500: "The AI service had an internal error. Please try again.",
    502: "The AI service had a temporary network problem. Please try again.",
    503: (
        "Google's Gemini AI is overloaded right now. Please click "
        "the button again in a minute; your inputs are kept."
    ),
    504: "The AI service took too long to respond. Please try again.",
}


def _status_code(error):

    code = getattr(error, "code", None)

    if isinstance(code, int):
        return code

    return None


def friendly_error_message(error):
    """Convert any exception into a short, user-safe message."""

    if isinstance(error, AIServiceError):
        return error.user_message

    # Validation errors are written for users already.
    if isinstance(error, ValueError):
        return str(error)

    code = _status_code(error)

    if code in _STATUS_MESSAGES:
        return _STATUS_MESSAGES[code]

    text = str(error).lower()

    if "api_key_invalid" in text or "api key not valid" in text:
        return _STATUS_MESSAGES[401]

    if "timeout" in text or "timed out" in text:
        return _STATUS_MESSAGES[504]

    if "connect" in text or "network" in text:
        return (
            "Could not reach the AI service. Please check the "
            "internet connection and try again."
        )

    return "Something went wrong while contacting the AI service. Please try again."


def log_error(context, error):
    """Record full technical details for developers only."""

    logger.error("%s: %s", context, error, exc_info=error)
