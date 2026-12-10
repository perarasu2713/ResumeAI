"""
AI resume generation.

Gemini output is normalised into the exact Markdown structure
that templates and document export expect, then validated.
"""

import re

from prompts.resume_prompts import (
    RESUME_SYSTEM_INSTRUCTION,
    build_resume_prompt,
)
from services.ai_errors import AIServiceError
from services.gemini_service import generate_text
from services.template_service import (
    canonical_section_name,
    parse_resume_markdown,
)


_FENCE = re.compile(r"^```[a-zA-Z]*\s*$")


def normalize_resume_markdown(text):
    """
    Repair common formatting variations in AI output:
    - code fences around the resume
    - text before the name line
    - name written as "## Name" or "**Name**"
    - "###" or non-standard section headings
    - "*" or "•" bullets
    - horizontal rules and excess blank lines
    """

    if not text or not text.strip():
        raise ValueError("Resume content is empty.")

    lines = [
        line.rstrip()
        for line in text.strip().splitlines()
        if not _FENCE.match(line.strip())
    ]

    # Drop any introduction text before the "# Name" line.
    for index, line in enumerate(lines):
        if re.match(r"^#\s+\S", line.strip()):
            lines = lines[index:]
            break
    else:
        # No "# " line: promote the first non-empty line to the name.
        for index, line in enumerate(lines):
            if line.strip():
                name = re.sub(r"^#+\s*", "", line.strip()).replace("**", "").strip()
                lines[index] = f"# {name}"
                lines = lines[index:]
                break

    normalized = []

    for line in lines:

        stripped = line.strip()

        if re.fullmatch(r"[-*_]{3,}", stripped):
            continue

        heading = re.match(r"^#{2,6}\s+(.+?)\s*$", stripped)

        if heading:
            if normalized and normalized[-1] != "":
                normalized.append("")

            normalized.append(f"## {canonical_section_name(heading.group(1))}")
            continue

        bullet = re.match(r"^(\s*)[*•●▪]\s+(.*)$", line)

        if bullet:
            line = f"{bullet.group(1)}- {bullet.group(2)}"

        if not stripped and normalized and normalized[-1] == "":
            continue

        normalized.append(line.rstrip())

    return "\n".join(normalized).strip() + "\n"


def generate_resume(profile):
    """Generate, normalise and validate a resume for this profile."""

    if not profile:
        raise ValueError("Please complete your Personal Information first.")

    prompt = build_resume_prompt(profile)

    raw_resume = generate_text(
        prompt=prompt,
        system_instruction=RESUME_SYSTEM_INSTRUCTION,
    )

    resume = normalize_resume_markdown(raw_resume)

    try:
        parse_resume_markdown(resume)

    except ValueError as error:
        raise AIServiceError(
            "The AI returned a resume in an unexpected format. "
            "Please click Generate again.",
            technical_detail=str(error),
        ) from error

    return resume
