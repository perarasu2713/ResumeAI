"""
Saves and restores each user's work between log-ins.

Only the user's own work is saved (profile, documents, analyses, jobs,
versions and design choices). Temporary interface state such as flash
messages, editor buffers and usage counters is left out on purpose.
"""

import hashlib
import json
import logging

from services.storage_service import get_store


logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1

PERSISTED_KEYS = (
    "user_profile",
    "generated_resume",
    "resume_generated",
    "selected_template",
    "template_color",
    "generated_cover_letter",
    "cover_letter_generated",
    "cover_letter_company",
    "skill_analysis",
    "ats_analysis",
    "ats_resume_name",
    "ats_job_text",
    "tracked_jobs",
    "doc_versions",
    "interview_questions",
    "interview_feedback",
    "interview_selected",
    "linkedin_content",
    "career_email",
    "nav_page",
)

# JSON turns integer dictionary keys into strings; these are restored.
INT_KEYED = {"interview_feedback"}

FINGERPRINT_KEY = "_workspace_fingerprint"


def _jsonable(value):
    """Return the value if it can be stored as JSON, else raise TypeError."""

    json.dumps(value)
    return value


def snapshot(state):
    """Collect the user's saved work from session state."""

    data = {"_schema": SCHEMA_VERSION}

    for key in PERSISTED_KEYS:
        if key not in state:
            continue

        value = state[key]

        try:
            data[key] = _jsonable(value)
        except (TypeError, ValueError):
            logger.warning("Skipped saving '%s': not JSON-serialisable", key)

    return data


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def restore(state, data):
    """Put saved work back into session state."""

    for key in PERSISTED_KEYS:
        if key not in (data or {}):
            continue

        value = data[key]

        if key in INT_KEYED and isinstance(value, dict):
            value = {int(k) if str(k).isdigit() else k: v for k, v in value.items()}

        state[key] = value

    state[FINGERPRINT_KEY] = fingerprint(snapshot(state))


def load_into(state, user, store=None):
    """Restore the user's saved work (if any). Returns True when work was found."""

    store = store or get_store()
    data = store.load_workspace(user.key)

    if data:
        restore(state, data)
        return True

    state[FINGERPRINT_KEY] = fingerprint(snapshot(state))
    return False


def save_if_changed(state, user, store=None):
    """
    Save the work when it changed since the last save.
    Returns True when a save happened. Never raises: a failed save is
    logged and retried on the next interaction.
    """

    data = snapshot(state)
    digest = fingerprint(data)

    if digest == state.get(FINGERPRINT_KEY):
        return False

    try:
        (store or get_store()).save_workspace(user.key, data)

    except Exception:
        logger.exception("Could not save the workspace")
        state["_workspace_save_failed"] = True
        return False

    state[FINGERPRINT_KEY] = digest
    state["_workspace_save_failed"] = False
    return True
