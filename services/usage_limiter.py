"""
AI usage protection for public deployments.

When the app is public, every visitor shares one Gemini API key and
its free-tier quota. Two safeguards keep the service available:

1. A per-session limit on AI requests (AI_SESSION_LIMIT, default 40).
2. A short cooldown between requests (AI_COOLDOWN_SECONDS, default 3),
   which stops accidental double clicks from sending duplicate calls.

Outside a running Streamlit app (unit tests, scripts) no limit applies.
"""

import time

from config.settings import get_setting
from services.ai_errors import AIServiceError


DEFAULT_SESSION_LIMIT = 40
DEFAULT_COOLDOWN_SECONDS = 3

COUNT_KEY = "_ai_request_count"
LAST_KEY = "_ai_last_request_time"


def _int_setting(name, default):

    try:
        value = int(get_setting(name, str(default)))
    except ValueError:
        return default

    return value if value >= 0 else default


def session_limit():
    """0 means unlimited."""
    return _int_setting("AI_SESSION_LIMIT", DEFAULT_SESSION_LIMIT)


def cooldown_seconds():
    return _int_setting("AI_COOLDOWN_SECONDS", DEFAULT_COOLDOWN_SECONDS)


def _session_state():
    """The current visitor's session, or None outside a Streamlit app."""

    try:
        from streamlit import runtime

        if not runtime.exists():
            return None

        import streamlit as st

        return st.session_state

    except Exception:
        return None


def check_and_record(state=None, now=None):
    """
    Raise AIServiceError if this session may not make another AI
    request; otherwise record the request.
    """

    state = _session_state() if state is None else state

    if state is None:
        return

    now = time.time() if now is None else now
    limit = session_limit()
    used = int(state.get(COUNT_KEY, 0))

    if limit and used >= limit:
        raise AIServiceError(
            f"You have used all {limit} AI requests for this session. "
            "This limit keeps the free AI service available for everyone. "
            "Download your documents, then reload the page later to continue."
        )

    last = state.get(LAST_KEY)
    wait = cooldown_seconds()

    if last is not None and wait and now - float(last) < wait:
        raise AIServiceError(
            "Please wait a few seconds before sending another AI request."
        )

    state[COUNT_KEY] = used + 1
    state[LAST_KEY] = now


def remaining(state=None):
    """AI requests left in this session, or None when unlimited/unknown."""

    state = _session_state() if state is None else state
    limit = session_limit()

    if state is None or not limit:
        return None

    return max(0, limit - int(state.get(COUNT_KEY, 0)))
