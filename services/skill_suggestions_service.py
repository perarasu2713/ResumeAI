
import json
import re

from json_repair import repair_json

from services.gemini_service import generate_text

from prompts.skill_suggestions_prompts import (
    build_skill_prompt,
    SKILL_SYSTEM_INSTRUCTION
)


# ==========================================
# PARSE AND VALIDATE GEMINI RESPONSE
# ==========================================

def parse_skill_response(response):

    """
    Safely parse, normalize and validate
    Gemini AI skill analysis response.
    """

    if not response or not isinstance(response, str):

        raise ValueError(
            "Gemini returned an empty or invalid response."
        )

    cleaned = response.strip()

    # ==========================================
    # REMOVE MARKDOWN CODE FENCES
    # ==========================================

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE
    )

    cleaned = re.sub(
        r"\s*```$",
        "",
        cleaned
    )

    # ==========================================
    # EXTRACT JSON OBJECT
    # ==========================================

    start = cleaned.find("{")
    end = cleaned.rfind("}")

    if start == -1 or end == -1:

        raise ValueError(
            "No JSON object found in Gemini response."
        )

    json_content = cleaned[start:end + 1]

    # ==========================================
    # PARSE JSON WITH REPAIR FALLBACK
    # ==========================================

    try:

        data = json.loads(json_content)

    except json.JSONDecodeError:

        try:

            repaired_json = repair_json(
                json_content,
                return_objects=False
            )

            data = json.loads(repaired_json)

        except Exception as error:

            raise ValueError(
                f"Could not parse Gemini skill analysis: {error}"
            )

    if not isinstance(data, dict):

        raise ValueError(
            "Gemini response must be a JSON object."
        )

    # ==========================================
    # NORMALIZE RESPONSE FIELD NAMES
    # ==========================================

    # Gemini may return either field name.
    # Support both formats.

    if "recommendations" not in data:

        data["recommendations"] = data.get(
            "recommended_skills",
            []
        )

    if "recommended_skills" not in data:

        data["recommended_skills"] = data.get(
            "recommendations",
            []
        )

    # ==========================================
    # VALIDATE REQUIRED FIELDS
    # ==========================================

    required_fields = [
        "required_skills",
        "matched_skills",
        "missing_skills",
        "recommendations"
    ]

    for field in required_fields:

        if field not in data:

            raise ValueError(
                f"Missing field in Gemini response: {field}"
            )

        if not isinstance(data[field], list):

            raise ValueError(
                f"Invalid response format for {field}."
            )

    # ==========================================
    # NORMALIZE SKILL VALUES
    # ==========================================

    for field in required_fields:

        data[field] = [
            str(skill).strip()
            for skill in data[field]
            if str(skill).strip()
        ]

    # Keep both recommendation names available
    # for compatibility with existing UI modules.

    data["recommended_skills"] = list(
        data["recommendations"]
    )

    # ==========================================
    # CALCULATE SKILL MATCH PERCENTAGE
    # ==========================================

    matched = {
        skill.casefold()
        for skill in data["matched_skills"]
    }

    missing = {
        skill.casefold()
        for skill in data["missing_skills"]
    }

    # Prevent duplicate skill counting.

    missing -= matched

    total = len(matched) + len(missing)

    if total > 0:

        data["match_percentage"] = round(
            len(matched) / total * 100
        )

    else:

        data["match_percentage"] = 0

    data["match_percentage_note"] = (
        "Indicative skill coverage based on "
        "matched and missing skills."
    )

    # ==========================================
    # VALIDATE OPTIONAL LEARNING ROADMAP
    # ==========================================

    if "learning_roadmap" in data:

        if not isinstance(
            data["learning_roadmap"],
            list
        ):

            raise ValueError(
                "Invalid learning roadmap format."
            )

    return data


# ==========================================
# GENERATE AI SKILL SUGGESTIONS
# ==========================================

def generate_skill_suggestions(profile, job_description):

    """
    Analyze candidate skills against
    the target job description.
    """

    if not profile:

        raise ValueError(
            "Candidate profile is required."
        )

    if not job_description or not job_description.strip():

        raise ValueError(
            "Job description is required."
        )

    # Build Gemini prompt.

    prompt = build_skill_prompt(
        profile=profile,
        job_description=job_description
    )

    # Generate Gemini response.

    response = generate_text(
        prompt=prompt,
        system_instruction=SKILL_SYSTEM_INSTRUCTION
    )

    # Parse and return structured result.

    return parse_skill_response(response)
