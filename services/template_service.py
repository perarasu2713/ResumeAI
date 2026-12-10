"""
Convert generated resume Markdown into structured data that
templates, previews and document export can use.

Section names are normalised (for example "EXPERIENCE" becomes
"WORK EXPERIENCE") so every template receives the same keys.
Content is preserved exactly; nothing is rewritten or invented.
"""

import re


SECTION_ALIASES = {
    "PROFESSIONAL SUMMARY": [
        "SUMMARY", "PROFILE", "PROFILE SUMMARY", "CAREER SUMMARY",
        "OBJECTIVE", "CAREER OBJECTIVE", "PROFESSIONAL PROFILE",
        "ABOUT ME",
    ],
    "TECHNICAL SKILLS": [
        "SKILLS", "KEY SKILLS", "CORE SKILLS", "SKILL SET",
        "TECHNICAL EXPERTISE", "CORE COMPETENCIES", "TECHNICAL SKILLSET",
    ],
    "WORK EXPERIENCE": [
        "EXPERIENCE", "PROFESSIONAL EXPERIENCE", "WORK HISTORY",
        "EMPLOYMENT", "EMPLOYMENT HISTORY", "RELEVANT EXPERIENCE",
    ],
    "INTERNSHIPS": [
        "INTERNSHIP", "INTERNSHIP EXPERIENCE", "INTERNSHIPS EXPERIENCE",
    ],
    "PROJECTS": [
        "ACADEMIC PROJECTS", "PERSONAL PROJECTS", "KEY PROJECTS",
        "PROJECT EXPERIENCE", "TECHNICAL PROJECTS",
    ],
    "EDUCATION": [
        "ACADEMIC BACKGROUND", "EDUCATIONAL QUALIFICATION",
        "EDUCATIONAL QUALIFICATIONS", "ACADEMIC QUALIFICATIONS",
    ],
    "CERTIFICATIONS": [
        "CERTIFICATES", "CERTIFICATION", "LICENSES AND CERTIFICATIONS",
        "LICENSES & CERTIFICATIONS", "COURSES AND CERTIFICATIONS",
    ],
    "ACHIEVEMENTS": [
        "AWARDS", "ACCOMPLISHMENTS", "HONORS", "HONOURS",
        "AWARDS AND ACHIEVEMENTS", "AWARDS & ACHIEVEMENTS",
    ],
    "LANGUAGES": ["LANGUAGES KNOWN", "LANGUAGE PROFICIENCY"],
}

_ALIAS_LOOKUP = {
    alias: canonical
    for canonical, aliases in SECTION_ALIASES.items()
    for alias in [canonical, *aliases]
}

PREFERRED_ORDER = [
    "PROFESSIONAL SUMMARY",
    "TECHNICAL SKILLS",
    "EDUCATION",
    "WORK EXPERIENCE",
    "INTERNSHIPS",
    "PROJECTS",
    "CERTIFICATIONS",
    "ACHIEVEMENTS",
    "LANGUAGES",
]


def canonical_section_name(title):
    """Map a heading such as '**Experience:**' to 'WORK EXPERIENCE'."""

    cleaned = re.sub(r"[*_:`]", "", title).strip().upper()
    cleaned = re.sub(r"\s+", " ", cleaned)

    return _ALIAS_LOOKUP.get(cleaned, cleaned)


def _clean_header_line(line):

    line = re.sub(r"^#+\s*", "", line)
    line = line.replace("**", "").strip()

    return line


def parse_resume_markdown(resume_content):
    """
    Convert resume Markdown into:
        {"name": str, "contact": str, "sections": {TITLE: markdown}}
    """

    if not isinstance(resume_content, str) or not resume_content.strip():
        raise ValueError("Resume content cannot be empty.")

    resume_data = {
        "name": "",
        "contact": "",
        "sections": {},
    }

    current_section = None
    header_lines = []

    for line in resume_content.strip().splitlines():

        stripped = line.strip()

        if not stripped or re.fullmatch(r"[-*_]{3,}", stripped):
            continue

        heading_match = re.match(r"^#{2,3}\s+(.+?)\s*$", stripped)

        if heading_match:
            current_section = canonical_section_name(heading_match.group(1))
            resume_data["sections"].setdefault(current_section, [])
            continue

        if current_section is None:
            header_lines.append(stripped)
        else:
            resume_data["sections"][current_section].append(line.rstrip())

    if header_lines:
        resume_data["name"] = _clean_header_line(header_lines[0])

    if len(header_lines) > 1:
        resume_data["contact"] = " | ".join(
            _clean_header_line(line) for line in header_lines[1:]
        )

    for section_name, content in resume_data["sections"].items():
        resume_data["sections"][section_name] = "\n".join(content).strip()

    if not resume_data["name"]:
        raise ValueError("Candidate name could not be identified in the resume.")

    if not resume_data["sections"]:
        raise ValueError(
            "No resume sections were found. "
            "Please generate a structured Markdown resume."
        )

    return resume_data


def get_template_sections(resume_data):
    """Return non-empty sections in a consistent display order."""

    sections = resume_data.get("sections", {})
    ordered_sections = []

    for section_name in PREFERRED_ORDER:
        if sections.get(section_name):
            ordered_sections.append(
                {"title": section_name, "content": sections[section_name]}
            )

    for section_name, content in sections.items():
        if section_name not in PREFERRED_ORDER and content:
            ordered_sections.append({"title": section_name, "content": content})

    return ordered_sections
