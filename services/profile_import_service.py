"""
Import an existing PDF or DOCX resume into a ResumeAI profile.

The AI only extracts; it is instructed to copy values exactly
and never invent. The result is normalised into the standard
profile shape so it behaves like a profile typed by hand.
"""

import json
import re

from json_repair import repair_json

from prompts.profile_import_prompts import (
    PROFILE_IMPORT_SYSTEM_INSTRUCTION,
    build_profile_import_prompt,
)
from services.ai_errors import AIServiceError
from services.gemini_service import generate_text
from services.profile_service import normalize_profile
from services.resume_parser import extract_resume_text


def parse_import_response(response_text):

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        (response_text or "").strip(),
        flags=re.IGNORECASE,
    ).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = repair_json(cleaned, return_objects=True)

    if not isinstance(data, dict):
        raise AIServiceError(
            "The AI could not read this resume. Please try another file "
            "or fill in your profile manually.",
            technical_detail="Import response was not a JSON object",
        )

    return normalize_profile(data)


def import_profile_from_resume(uploaded_file):
    """Extract text from an uploaded resume and convert it to a profile."""

    resume_text = extract_resume_text(uploaded_file)

    response = generate_text(
        prompt=build_profile_import_prompt(resume_text),
        system_instruction=PROFILE_IMPORT_SYSTEM_INSTRUCTION,
    )

    return parse_import_response(response)
