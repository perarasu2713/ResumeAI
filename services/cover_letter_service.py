
from services.gemini_service import generate_text
from datetime import date

from prompts.cover_letter_prompts import (
    build_cover_letter_prompt,
    COVER_LETTER_SYSTEM_INSTRUCTION
)


def generate_cover_letter(
    profile,
    company_name,
    job_title,
    job_description,
    hiring_manager="",
    tone="Professional",
    length="Standard",
    highlights=None,
):

    """
    Generate a personalized cover letter
    using candidate information and Gemini AI.
    """

    if not profile:
        raise ValueError(
            "Please complete Personal Information first."
        )

    prompt = build_cover_letter_prompt(
    profile=profile,
    company_name=company_name,
    job_title=job_title,
    job_description=job_description,
    hiring_manager=hiring_manager,
    current_date=date.today().strftime("%B %d, %Y"),
    tone=tone,
    length=length,
    highlights=highlights or [],
)

    result = generate_text(
        prompt=prompt,
        system_instruction=COVER_LETTER_SYSTEM_INSTRUCTION
    )

    if not result or not result.strip():
        raise RuntimeError(
            "Gemini returned empty cover letter content."
        )

    return result.strip()
