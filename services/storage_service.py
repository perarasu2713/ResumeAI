"""
Storage for user accounts and saved work.

Two interchangeable back ends share one small interface:

* SupabaseStore: a free Supabase Postgres database reached through its
  REST API with the project's secret key. Used on Streamlit Cloud, where
  files written by the app are wiped whenever it restarts.
* SQLiteStore: a local file (data/resumeai.db). Used on a laptop when no
  Supabase settings are present, so the app runs with zero setup.

Only server-side code ever sees the secret key; it is never sent to
the browser.
"""

import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

import requests

from config.settings import get_storage_settings


logger = logging.getLogger(__name__)

REQUEST_TIMEOUT = 15
USERS_TABLE = "app_users"
WORKSPACES_TABLE = "workspaces"


class StorageError(Exception):
    """The account database could not be reached or answered with an error."""


class DuplicateError(StorageError):
    """A row with the same primary key already exists."""


def _now():
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------
# Supabase (production)
# ---------------------------------------------------------------

class SupabaseStore:

    name = "Supabase"

    def __init__(self, url, key, session=None):
        self.base = f"{url.rstrip('/')}/rest/v1"
        self.headers = {"apikey": key, "Content-Type": "application/json"}

        # Legacy service_role keys are JWTs and also go in Authorization.
        # New sb_secret_ keys must be sent only in the apikey header.
        if key.startswith("eyJ"):
            self.headers["Authorization"] = f"Bearer {key}"

        self.http = session or requests.Session()

    def _call(self, method, table, params=None, body=None, prefer=None):

        headers = dict(self.headers)

        if prefer:
            headers["Prefer"] = prefer

        try:
            response = self.http.request(
                method,
                f"{self.base}/{table}",
                params=params,
                data=json.dumps(body) if body is not None else None,
                headers=headers,
                timeout=REQUEST_TIMEOUT,
            )

        except requests.RequestException as error:
            raise StorageError("Could not reach the account database. Please try again.") from error

        if response.status_code == 409:
            raise DuplicateError("This record already exists.")

        if response.status_code >= 400:
            # Log the reason for the operator, never the key.
            logger.error("Supabase %s %s failed: %s %s", method, table, response.status_code, response.text[:300])
            raise StorageError("The account database returned an error. Please try again in a moment.")

        if not response.text:
            return []

        return response.json()

    # Users (email and password accounts)

    def get_user(self, email):
        rows = self._call("GET", USERS_TABLE, params={"email": f"eq.{email}", "select": "*", "limit": "1"})
        return rows[0] if rows else None

    def create_user(self, email, name, password_hash):
        """Return True when created, False when the email is already registered."""

        if self.get_user(email):
            return False

        try:
            self._call(
                "POST",
                USERS_TABLE,
                body={"email": email, "name": name, "password_hash": password_hash, "created_at": _now()},
                prefer="return=minimal",
            )
        except DuplicateError:
            return False

        return True

    def touch_login(self, email):
        self._call("PATCH", USERS_TABLE, params={"email": f"eq.{email}"}, body={"last_login": _now()},
                   prefer="return=minimal")

    def update_password(self, email, password_hash):
        self._call("PATCH", USERS_TABLE, params={"email": f"eq.{email}"}, body={"password_hash": password_hash},
                   prefer="return=minimal")

    def delete_user(self, email):
        self._call("DELETE", USERS_TABLE, params={"email": f"eq.{email}"}, prefer="return=minimal")

    # Saved work

    def load_workspace(self, user_key):
        rows = self._call("GET", WORKSPACES_TABLE,
                          params={"user_key": f"eq.{user_key}", "select": "data", "limit": "1"})
        return rows[0]["data"] if rows else None

    def save_workspace(self, user_key, data):
        self._call(
            "POST",
            WORKSPACES_TABLE,
            params={"on_conflict": "user_key"},
            body={"user_key": user_key, "data": data, "updated_at": _now()},
            prefer="resolution=merge-duplicates,return=minimal",
        )

    def delete_workspace(self, user_key):
        self._call("DELETE", WORKSPACES_TABLE, params={"user_key": f"eq.{user_key}"}, prefer="return=minimal")


# ---------------------------------------------------------------
# SQLite (local development)
# ---------------------------------------------------------------

class SQLiteStore:

    name = "local file"

    def __init__(self, path):
        self.path = str(path)

        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)

        self.lock = threading.Lock()
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS {USERS_TABLE} (
                email TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT,
                last_login TEXT
            );
            CREATE TABLE IF NOT EXISTS {WORKSPACES_TABLE} (
                user_key TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                updated_at TEXT
            );
            """
        )

    def _run(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args).fetchall()

    def get_user(self, email):
        rows = self._run(f"SELECT * FROM {USERS_TABLE} WHERE email = ?", (email,))
        return dict(rows[0]) if rows else None

    def create_user(self, email, name, password_hash):
        try:
            self._run(
                f"INSERT INTO {USERS_TABLE} (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (email, name, password_hash, _now()),
            )
        except sqlite3.IntegrityError:
            return False
        return True

    def touch_login(self, email):
        self._run(f"UPDATE {USERS_TABLE} SET last_login = ? WHERE email = ?", (_now(), email))

    def update_password(self, email, password_hash):
        self._run(f"UPDATE {USERS_TABLE} SET password_hash = ? WHERE email = ?", (password_hash, email))

    def delete_user(self, email):
        self._run(f"DELETE FROM {USERS_TABLE} WHERE email = ?", (email,))

    def load_workspace(self, user_key):
        rows = self._run(f"SELECT data FROM {WORKSPACES_TABLE} WHERE user_key = ?", (user_key,))
        return json.loads(rows[0]["data"]) if rows else None

    def save_workspace(self, user_key, data):
        self._run(
            f"""INSERT INTO {WORKSPACES_TABLE} (user_key, data, updated_at) VALUES (?, ?, ?)
                ON CONFLICT(user_key) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at""",
            (user_key, json.dumps(data), _now()),
        )

    def delete_workspace(self, user_key):
        self._run(f"DELETE FROM {WORKSPACES_TABLE} WHERE user_key = ?", (user_key,))


# ---------------------------------------------------------------
# Selection
# ---------------------------------------------------------------

_store = None
_store_signature = None
_store_lock = threading.Lock()


def get_store():
    """Return the shared store for the current settings (created once)."""

    global _store, _store_signature

    settings = get_storage_settings()
    signature = (settings.supabase_url, settings.supabase_key, settings.local_db_path)

    with _store_lock:
        if _store is None or signature != _store_signature:
            if settings.uses_supabase:
                _store = SupabaseStore(settings.supabase_url, settings.supabase_key)
            else:
                _store = SQLiteStore(settings.local_db_path)
            _store_signature = signature

        return _store


def reset_store():
    """Forget the cached store (used by tests)."""

    global _store, _store_signature

    with _store_lock:
        _store = None
        _store_signature = None
