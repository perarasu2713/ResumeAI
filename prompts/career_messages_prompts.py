"""Prompts for LinkedIn content and job-search emails."""

import json

from prompts.common import date_context
from services.profile_service import clean_profile_for_ai


MESSAGES_SYSTEM_INSTRUCTION = """
You write professional career content for students and early-career
candidates: LinkedIn profiles and job-search emails.

Rules:
1. Use only facts from the candidate profile and the details given.
2. Never invent experience, employers, numbers, awards or skills.
3. Sound like a real person: warm, confident, specific, no clichés
   such as "passionate go-getter" or "synergy".
4. Keep emails short enough to read on a phone.
5. Never invent a recipient's name; use the one given or a neutral greeting.
6. Return valid JSON only, with no Markdown code fences.
"""

EMAIL_TYPES = {
    "Recruiter outreach": "A short first message to a recruiter or hiring manager asking to be considered for a role.",
    "Application follow-up": "A polite follow-up about an application already submitted, about one week later.",
    "Interview thank-you": "A thank-you email sent within 24 hours after an interview.",
    "Referral request": "A request to a connection (alumnus, senior, acquaintance) for a referral or advice.",
    "Internship enquiry": "An enquiry asking whether internship opportunities are available.",
}


def build_linkedin_prompt(profile):

    return f"""
Write LinkedIn profile content for this candidate.

CANDIDATE PROFILE:
{json.dumps(clean_profile_for_ai(profile), indent=2, ensure_ascii=False)}

Return JSON:
{{
  "headlines": ["3 different headlines, each under 220 characters, using real skills and the target role"],
  "about": "an About section of 150-250 words in first person, built only from the profile",
  "featured_skills": ["the 5 most relevant skills to pin on the profile, from the profile only"],
  "tips": ["3 short, specific tips for this candidate's LinkedIn profile"]
}}
"""


def build_email_prompt(profile, email_type, details):

    description = EMAIL_TYPES.get(email_type, EMAIL_TYPES["Recruiter outreach"])

    return f"""
{date_context()}

Write this email: {email_type}. {description}

DETAILS FROM THE CANDIDATE:
{json.dumps({k: v for k, v in details.items() if str(v).strip()}, indent=2, ensure_ascii=False)}

CANDIDATE PROFILE (facts only):
{json.dumps(clean_profile_for_ai(profile), indent=2, ensure_ascii=False)}

Return JSON:
{{
  "subject": "a clear subject line",
  "body": "the email body with greeting and sign-off, under 180 words"
}}
"""
