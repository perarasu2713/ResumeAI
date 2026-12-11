"""
Central application settings for ResumeAI.

Values are read in this order:
1. Environment variables (including the local .env file).
2. Streamlit secrets (.streamlit/secrets.toml locally,
   or the "Secrets" panel on Streamlit Community Cloud).
3. Safe defaults defined below.

The API key itself is never hard-coded.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_GEMINI_FALLBACK_MODEL = "gemini-3.6-flash"
DEFAULT_MAX_OUTPUT_TOKENS = 8192
DEFAULT_THINKING_LEVEL = "minimal"
DEFAULT_RETRY_ROUNDS = 3
DEFAULT_TIMEOUT_SECONDS = 25
DEFAULT_TIME_BUDGET_SECONDS = 15
VALID_THINKING_LEVELS = {"minimal", "low", "medium", "high", "none"}


def _read_streamlit_secret(name):
    """Return a root-level Streamlit secret, or "" if unavailable."""

    try:
        import streamlit as st

        value = st.secrets.get(name, "")

    except Exception:
        # No secrets.toml file, or Streamlit is not running.
        return ""

    return str(value).strip() if value is not None else ""


def get_setting(name, default=""):
    """Read one setting from the environment, then Streamlit secrets."""

    value = os.getenv(name, "").strip()

    if value:
        return value

    value = _read_streamlit_secret(name)

    if value:
        return value

    return default


def _read_int(name, default):

    raw_value = get_setting(name, str(default))

    try:
        value = int(raw_value)

    except ValueError:
        return default

    return value if value > 0 else default


def _read_thinking_level():
    """
    How much internal reasoning Gemini does before answering.
    Lower is faster. "none" sends no thinking setting at all.
    """

    level = get_setting("GEMINI_THINKING_LEVEL", DEFAULT_THINKING_LEVEL).lower()

    return level if level in VALID_THINKING_LEVELS else DEFAULT_THINKING_LEVEL


# Model families that cannot write text replies (image, speech, embeddings).
NON_TEXT_MODEL_MARKERS = ("image", "tts", "embedding", "audio", "live", "veo", "imagen")


def is_text_model(name):
    """False for models that generate images, audio or embeddings instead of text."""

    lowered = name.lower()

    return not any(marker in lowered for marker in NON_TEXT_MODEL_MARKERS)


@dataclass(frozen=True)
class GeminiSettings:
    api_key: str
    model: str
    fallback_model: str
    max_output_tokens: int
    thinking_level: str
    extra_models: tuple = ()
    retry_rounds: int = DEFAULT_RETRY_ROUNDS
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    time_budget_seconds: int = DEFAULT_TIME_BUDGET_SECONDS

    @property
    def model_chain(self):
        """Primary, fallback and extra models, in order, without duplicates."""

        chain = []

        for name in (self.model, self.fallback_model, *self.extra_models):
            name = (name or "").strip()

            if name and name not in chain and is_text_model(name):
                chain.append(name)

        return chain


def get_gemini_settings():
    """
    Read Gemini settings at call time.

    Reading at call time (instead of once at import) lets
    tests and deployments change values without restarting.
    """

    return GeminiSettings(
        api_key=get_setting("GEMINI_API_KEY"),
        model=get_setting("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        fallback_model=get_setting(
            "GEMINI_FALLBACK_MODEL",
            DEFAULT_GEMINI_FALLBACK_MODEL,
        ),
        max_output_tokens=_read_int(
            "GEMINI_MAX_OUTPUT_TOKENS",
            DEFAULT_MAX_OUTPUT_TOKENS,
        ),
        thinking_level=_read_thinking_level(),
        extra_models=tuple(
            name.strip()
            for name in get_setting("GEMINI_EXTRA_MODELS", "").split(",")
            if name.strip()
        ),
        retry_rounds=min(_read_int("GEMINI_RETRY_ROUNDS", DEFAULT_RETRY_ROUNDS), 5),
        timeout_seconds=_read_int("GEMINI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS),
        time_budget_seconds=_read_int("GEMINI_TIME_BUDGET_SECONDS", DEFAULT_TIME_BUDGET_SECONDS),
    )


def validate_settings():
    """Raise a clear error when required configuration is missing."""

    if not get_gemini_settings().api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing. Add it to your .env file "
            "locally, or to the app's Secrets on Streamlit Cloud."
        )

    return True


# Backward-compatible module constants (read once at import).
_settings = get_gemini_settings()

GEMINI_API_KEY = _settings.api_key
GEMINI_MODEL = _settings.model
GEMINI_FALLBACK_MODEL = _settings.fallback_model


# ---------------------------------------------------------------
# Optional backup AI provider (Groq). Off unless GROQ_API_KEY is set.
# ---------------------------------------------------------------

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GROQ_MAX_TOKENS = 4096


@dataclass(frozen=True)
class GroqSettings:
    api_key: str
    model: str
    max_output_tokens: int
    timeout_seconds: int

    @property
    def enabled(self):
        return bool(self.api_key)


def get_groq_settings():
    """Groq backup settings. enabled is False when no key is configured."""

    return GroqSettings(
        api_key=get_setting("GROQ_API_KEY", "").strip(),
        model=get_setting("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL,
        max_output_tokens=min(_read_int("GROQ_MAX_TOKENS", DEFAULT_GROQ_MAX_TOKENS), 8192),
        timeout_seconds=_read_int("GEMINI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS),
    )


# ---------------------------------------------------------------
# Accounts and saved work
# ---------------------------------------------------------------

DEFAULT_LOCAL_DB = BASE_DIR / "data" / "resumeai.db"


@dataclass(frozen=True)
class StorageSettings:
    """Where user accounts and saved work are kept."""

    supabase_url: str
    supabase_key: str
    local_db_path: str

    @property
    def uses_supabase(self):
        return bool(self.supabase_url and self.supabase_key)


def get_storage_settings():
    """
    Supabase is used when SUPABASE_URL and SUPABASE_SECRET_KEY are set
    (required on Streamlit Cloud, where local files are wiped on restart).
    Otherwise a local SQLite file is used, which suits a laptop.
    """

    return StorageSettings(
        supabase_url=get_setting("SUPABASE_URL", "").strip().rstrip("/"),
        supabase_key=get_setting("SUPABASE_SECRET_KEY", "").strip(),
        local_db_path=get_setting("RESUMEAI_DB_PATH", str(DEFAULT_LOCAL_DB)),
    )


def google_login_configured():
    """
    True when Streamlit's built-in Google login is set up in secrets:
    an [auth] section with redirect_uri and cookie_secret, plus
    [auth.google] with client_id, client_secret and server_metadata_url.
    """

    try:
        import streamlit as st

        auth = st.secrets.get("auth", {})
        google = auth.get("google", {}) if auth else {}

        needed_auth = ("redirect_uri", "cookie_secret")
        needed_google = ("client_id", "client_secret", "server_metadata_url")

        return all(str(auth.get(k, "")).strip() for k in needed_auth) and all(
            str(google.get(k, "")).strip() for k in needed_google
        )

    except Exception:
        return False
