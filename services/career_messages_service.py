"""LinkedIn profile content and job-search emails, grounded in the profile."""

from prompts.career_messages_prompts import (
    EMAIL_TYPES,
    MESSAGES_SYSTEM_INSTRUCTION,
    build_email_prompt,
    build_linkedin_prompt,
)
from services.ai_errors import AIServiceError
from services.gemini_service import generate_text
from services.json_utils import parse_json_object, text_list


LINKEDIN_HEADLINE_LIMIT = 220


def parse_linkedin(response_text):

    data = parse_json_object(response_text, "LinkedIn content")

    headlines = [h[:LINKEDIN_HEADLINE_LIMIT].strip() for h in text_list(data.get("headlines"), 3)]
    about = str(data.get("about") or "").strip()

    if not headlines and not about:
        raise AIServiceError("No LinkedIn content was returned. Please try again.")

    return {
        "headlines": headlines,
        "about": about,
        "featured_skills": text_list(data.get("featured_skills"), 5),
        "tips": text_list(data.get("tips"), 3),
    }


def generate_linkedin(profile):

    response = generate_text(
        prompt=build_linkedin_prompt(profile),
        system_instruction=MESSAGES_SYSTEM_INSTRUCTION,
    )

    return parse_linkedin(response)


def parse_email(response_text):

    data = parse_json_object(response_text, "email")
    body = str(data.get("body") or "").strip()

    if not body:
        raise AIServiceError("No email text was returned. Please try again.")

    return {"subject": str(data.get("subject") or "").strip(), "body": body}


def generate_email(profile, email_type, details):

    if email_type not in EMAIL_TYPES:
        raise ValueError("Please choose an email type.")

    response = generate_text(
        prompt=build_email_prompt(profile, email_type, details or {}),
        system_instruction=MESSAGES_SYSTEM_INSTRUCTION,
    )

    return parse_email(response)
