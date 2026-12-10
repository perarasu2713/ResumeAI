"""
ATS and HR panel review.

Combines three independent sources so no single one can mislead:
1. Rule-based checks in Python (deterministic, see ats_checks.py).
2. Keyword coverage calculated in Python against the real resume text.
3. An AI hiring panel (ATS parser, recruiter, hiring manager).

The overall score is an application-level estimate, never an
official score from a commercial ATS.
"""

import json
import re

from json_repair import repair_json

from prompts.ats_prompts import ATS_SYSTEM_INSTRUCTION, build_ats_prompt
from services.ats_checks import category_scores, overall_score, run_checks
from services.gemini_service import generate_text


SHORTLIST_VALUES = {"Yes", "Maybe", "No"}
RATING_VALUES = {"Strong", "Good", "Needs work"}


def _text_list(value, limit=None):

    if not isinstance(value, list):
        return []

    items = [str(item).strip() for item in value if item is not None and str(item).strip()]

    return items[:limit] if limit else items


def _score(value):

    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return None


def _reviewer(raw, text_fields, list_fields):

    raw = raw if isinstance(raw, dict) else {}
    result = {"score": _score(raw.get("score"))}

    for field in text_fields:
        result[field] = str(raw.get(field) or "").strip()

    for field in list_fields:
        result[field] = _text_list(raw.get(field), 6)

    return result


def _parse_ai_response(response_text):
    """Parse, repair and normalise the panel's JSON response."""

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$", "", (response_text or "").strip(), flags=re.IGNORECASE
    ).strip()

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError:
        result = repair_json(cleaned, return_objects=True)

    if not isinstance(result, dict):
        raise ValueError("The AI returned an analysis in an unexpected format. Please try again.")

    panel = result.get("panel") if isinstance(result.get("panel"), dict) else {}

    recruiter = _reviewer(panel.get("recruiter"), ["shortlist", "first_impression"], ["strengths", "concerns"])
    if recruiter["shortlist"].title() not in SHORTLIST_VALUES:
        recruiter["shortlist"] = "Maybe"
    else:
        recruiter["shortlist"] = recruiter["shortlist"].title()

    normalised = {
        "required_keywords": _text_list(result.get("required_keywords"), 25),
        "panel": {
            "ats_parser": _reviewer(panel.get("ats_parser"), ["verdict"], ["findings"]),
            "recruiter": recruiter,
            "hiring_manager": _reviewer(
                panel.get("hiring_manager"), ["technical_fit"], ["strengths", "gaps", "interview_questions"]
            ),
        },
        "section_feedback": [],
        "bullet_rewrites": [],
        "red_flags": _text_list(result.get("red_flags"), 6),
        "strengths": _text_list(result.get("strengths"), 8),
        "recommendations": _text_list(result.get("recommendations"), 8),
        "formatting_feedback": _text_list(result.get("formatting_feedback"), 8),
        "summary": str(result.get("summary") or "").strip(),
    }

    for item in result.get("section_feedback") or []:
        if isinstance(item, dict) and str(item.get("feedback") or "").strip():
            rating = str(item.get("rating") or "Good").strip()
            normalised["section_feedback"].append({
                "section": str(item.get("section") or "General").strip(),
                "rating": rating if rating in RATING_VALUES else "Good",
                "feedback": str(item["feedback"]).strip(),
            })

    for item in (result.get("bullet_rewrites") or [])[:3]:
        if isinstance(item, dict) and item.get("original") and item.get("improved"):
            normalised["bullet_rewrites"].append({
                "original": str(item["original"]).strip(),
                "improved": str(item["improved"]).strip(),
                "reason": str(item.get("reason") or "").strip(),
            })

    if not normalised["required_keywords"]:
        raise ValueError(
            "The AI could not identify job-related keywords. "
            "Please provide a more detailed job description."
        )

    return normalised


def _calculate_keyword_coverage(required_keywords, resume_text):
    """
    Keyword coverage measured against the actual resume text,
    so it cannot be inflated by the AI.
    """

    normalized_resume = re.sub(r"\s+", " ", resume_text.lower())

    unique_keywords = list(dict.fromkeys(k.strip() for k in required_keywords if k.strip()))

    matched, missing = [], []

    for keyword in unique_keywords:
        pattern = r"(?<![a-z0-9])" + re.escape(keyword.lower()) + r"(?![a-z0-9])"
        (matched if re.search(pattern, normalized_resume) else missing).append(keyword)

    total = len(unique_keywords)

    return {
        "match_percentage": round(len(matched) / total * 100, 2) if total else 0,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "total_keywords": total,
    }


def analyze_resume(resume_text, job_description, pages=None):
    """Full review of a resume against a job description."""

    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text cannot be empty.")

    if not job_description or not job_description.strip():
        raise ValueError("Please provide a job description.")

    checks = run_checks(resume_text, pages)

    response = generate_text(
        prompt=build_ats_prompt(resume_text, job_description),
        system_instruction=ATS_SYSTEM_INSTRUCTION,
    )

    analysis = _parse_ai_response(response)
    coverage = _calculate_keyword_coverage(analysis["required_keywords"], resume_text)

    analysis.update(coverage)
    analysis["checks"] = checks
    analysis["category_scores"] = {"Keywords": round(coverage["match_percentage"]), **category_scores(checks)}
    analysis["overall_score"] = overall_score(checks, coverage["match_percentage"])
    analysis["pages"] = pages
    analysis["word_count"] = len(re.findall(r"[A-Za-z][A-Za-z+#.\-]*", resume_text))

    return analysis
