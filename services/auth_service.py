"""
Account logic for ResumeAI: sign-up, log-in and password hashing.

Passwords are never stored. Each one is turned into a salted scrypt
hash (Python standard library, memory-hard, designed for passwords),
and a log-in compares hashes in constant time.

Saved work is keyed by "<provider>:<email>", so an email-and-password
account and a Google account are always separate, even when they share
an address. Nobody can reach a Google user's work by registering a
password account with that user's email.
"""

import base64
import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass

from services.storage_service import get_store


SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1
SALT_BYTES = 16
KEY_BYTES = 32

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_NAME_LENGTH = 80

# Simple brute-force brake for one browser session.
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 60

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

GENERIC_LOGIN_ERROR = "Incorrect email or password."


class AuthError(Exception):
    """A problem the user can fix (shown as is on the login page)."""


@dataclass(frozen=True)
class AccountUser:
    provider: str  # "password" or "google"
    email: str
    name: str

    @property
    def key(self):
        return user_key(self.provider, self.email)

    @property
    def initials(self):
        parts = [part for part in re_split_name(self.name or self.email) if part]
        return "".join(part[0] for part in parts[:2]).upper() or "U"

    def to_dict(self):
        return {"provider": self.provider, "email": self.email, "name": self.name}

    @classmethod
    def from_dict(cls, data):
        return cls(provider=data["provider"], email=data["email"], name=data.get("name") or "")


def re_split_name(text):
    return re.split(r"[\s._@-]+", str(text))


def normalize_email(email):
    return str(email or "").strip().lower()


def user_key(provider, email):
    return f"{provider}:{normalize_email(email)}"


# ---------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------

def _b64(raw):
    return base64.b64encode(raw).decode("ascii")


def hash_password(password):
    """Return a self-describing salted scrypt hash string."""

    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P, dklen=KEY_BYTES
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${_b64(salt)}${_b64(derived)}"


def verify_password(password, stored):
    """True when the password matches the stored hash (constant-time compare)."""

    try:
        scheme, n, r, p, salt, expected = str(stored).split("$")

        if scheme != "scrypt":
            return False

        expected = base64.b64decode(expected)
        derived = hashlib.scrypt(
            str(password).encode("utf-8"),
            salt=base64.b64decode(salt),
            n=int(n), r=int(r), p=int(p),
            dklen=len(expected),
        )

    except (ValueError, TypeError):
        return False

    return hmac.compare_digest(derived, expected)


# ---------------------------------------------------------------
# Validation
# ---------------------------------------------------------------

def validate_email(email):

    email = normalize_email(email)

    if not email:
        raise AuthError("Enter your email address.")

    if len(email) > 254 or not EMAIL_PATTERN.match(email):
        raise AuthError("Enter a valid email address, for example name@example.com.")

    return email


def password_problems(password):
    """List what a new password still needs (empty list = acceptable)."""

    password = password or ""
    problems = []

    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"at least {MIN_PASSWORD_LENGTH} characters")
    if not re.search(r"[A-Za-z]", password):
        problems.append("a letter")
    if not re.search(r"\d", password):
        problems.append("a number")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"no more than {MAX_PASSWORD_LENGTH} characters")

    return problems


# ---------------------------------------------------------------
# Sign up and log in
# ---------------------------------------------------------------

def sign_up(name, email, password, confirm, store=None):

    store = store or get_store()

    name = " ".join(str(name or "").split())

    if not name:
        raise AuthError("Enter your full name.")
    if len(name) > MAX_NAME_LENGTH:
        raise AuthError(f"Please keep your name under {MAX_NAME_LENGTH} characters.")

    email = validate_email(email)

    problems = password_problems(password)
    if problems:
        raise AuthError("Your password needs " + ", ".join(problems) + ".")

    if password != confirm:
        raise AuthError("The two passwords do not match.")

    if not store.create_user(email, name, hash_password(password)):
        raise AuthError("An account with this email already exists. Please log in instead.")

    return AccountUser(provider="password", email=email, name=name)


def log_in(email, password, store=None):

    store = store or get_store()

    email = normalize_email(email)

    if not email or not password:
        raise AuthError("Enter your email and password.")

    record = store.get_user(email)

    if not record or not verify_password(password, record.get("password_hash")):
        raise AuthError(GENERIC_LOGIN_ERROR)

    try:
        store.touch_login(email)
    except Exception:
        pass  # A missed "last login" time must never block a valid log-in.

    return AccountUser(provider="password", email=email, name=record.get("name") or email)


def change_password(user, current, new, confirm, store=None):

    store = store or get_store()

    if user.provider != "password":
        raise AuthError("This account signs in with Google, so it has no ResumeAI password.")

    record = store.get_user(user.email)

    if not record or not verify_password(current, record.get("password_hash")):
        raise AuthError("Your current password is not correct.")

    problems = password_problems(new)
    if problems:
        raise AuthError("Your new password needs " + ", ".join(problems) + ".")

    if new != confirm:
        raise AuthError("The two new passwords do not match.")

    store.update_password(user.email, hash_password(new))


def delete_account(user, store=None):
    """Remove the account and all of its saved work."""

    store = store or get_store()

    store.delete_workspace(user.key)

    if user.provider == "password":
        store.delete_user(user.email)


# ---------------------------------------------------------------
# Brute-force brake (per browser session)
# ---------------------------------------------------------------

def lockout_remaining(state, now=None):
    """Seconds left before another log-in attempt is allowed (0 = allowed)."""

    now = now or time.time()
    until = state.get("auth_locked_until", 0)

    return max(0, int(until - now + 0.999)) if until > now else 0


def record_failed_attempt(state, now=None):

    now = now or time.time()
    failures = state.get("auth_failures", 0) + 1
    state["auth_failures"] = failures

    if failures >= MAX_FAILED_ATTEMPTS:
        state["auth_locked_until"] = now + LOCKOUT_SECONDS
        state["auth_failures"] = 0


def clear_failed_attempts(state):
    state["auth_failures"] = 0
    state["auth_locked_until"] = 0
