"""
AI writer: improve the bullet points of one experience or project
entry. The user reviews the suggestion and accepts or discards it.
"""

import json
import re

from json_repair import repair_json

from prompts.writer_prompts import WRITER_SYSTEM_INSTRUCTION, build_writer_prompt
from services.ai_errors import AIServiceError
from services.gemini_service import generate_text


def parse_bullets(response_text):

    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", (response_text or "").strip()).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = repair_json(cleaned, return_objects=True)

    bullets = data.get("bullets") if isinstance(data, dict) else data

    if not isinstance(bullets, list):
        raise AIServiceError("The AI suggestion could not be read. Please try again.")

    cleaned_bullets = [
        str(b).strip().lstrip("-•* ").strip()
        for b in bullets
        if str(b).strip()
    ][:5]

    if not cleaned_bullets:
        raise AIServiceError("The AI returned no suggestions. Please try again.")

    return cleaned_bullets


def improve_highlights(entry, section, target_role="", job_description=""):
    """Return improved bullet points for one entry, grounded in its own text."""

    response = generate_text(
        prompt=build_writer_prompt(entry, section, target_role, job_description),
        system_instruction=WRITER_SYSTEM_INSTRUCTION,
    )

    return parse_bullets(response)
