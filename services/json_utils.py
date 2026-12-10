"""Robust JSON parsing for AI responses (code fences, small syntax slips)."""

import json
import re

from json_repair import repair_json

from services.ai_errors import AIServiceError


def parse_json_object(response_text, what="response"):
    """Return a dict from an AI response, repairing minor JSON errors."""

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$", "", (response_text or "").strip(), flags=re.IGNORECASE
    ).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = repair_json(cleaned, return_objects=True)

    if not isinstance(data, dict):
        raise AIServiceError(f"The AI {what} could not be read. Please try again.")

    return data


def text_list(value, limit=None):
    """Clean list of non-empty strings."""

    if not isinstance(value, list):
        return []

    items = [str(v).strip() for v in value if v is not None and str(v).strip()]

    return items[:limit] if limit else items


def bounded_int(value, low, high, default=None):

    try:
        return max(low, min(high, int(round(float(value)))))
    except (TypeError, ValueError):
        return default
