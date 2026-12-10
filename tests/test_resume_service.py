"""Offline tests for resume normalisation and generation."""

import pytest

from services import resume_service
from services.ai_errors import AIServiceError
from services.resume_service import normalize_resume_markdown
from services.template_service import parse_resume_markdown


# Real Gemini output captured during manual testing on Day 1.
REAL_GEMINI_OUTPUT = """# PERARASU M
Chennai, India | +910000000000 | candidate@example.com
[LinkedIn](https://www.linkedin.com/in/example/) | [GitHub](https://github.com/example)

---

### PROFESSIONAL SUMMARY
Aspiring Software Developer with a foundation in Python and SQL.

---

### TECHNICAL SKILLS
* **Programming Languages:** Python, Java, SQL
* **Developer Tools:** Git

---

### EDUCATION
**B.Tech in Information Technology**
ABC College of Engineering

---

### PROJECTS
**ResumeAI** | *Python, Streamlit, Gemini API*
* Developed an AI-powered web application.
"""


def test_real_gemini_output_is_normalised_and_parsable():

    result = normalize_resume_markdown(REAL_GEMINI_OUTPUT)

    assert result.startswith("# PERARASU M")
    assert "### " not in result
    assert "---" not in result
    assert "\n* " not in result
    assert "- **Programming Languages:** Python, Java, SQL" in result

    parsed = parse_resume_markdown(result)

    assert parsed["name"] == "PERARASU M"
    assert list(parsed["sections"]) == [
        "PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "EDUCATION", "PROJECTS",
    ]


def test_code_fences_and_introduction_are_removed():

    raw = (
        "Here is your resume:\n```markdown\n# Jane Doe\n"
        "jane@example.com\n## SUMMARY\nDeveloper.\n```"
    )

    result = normalize_resume_markdown(raw)

    assert result.startswith("# Jane Doe")
    assert "```" not in result
    assert "Here is your resume" not in result
    assert "## PROFESSIONAL SUMMARY" in result


def test_name_written_as_level_two_heading_is_repaired():

    raw = "**Jane Doe**\njane@example.com\n## SKILLS\n- Python"

    result = normalize_resume_markdown(raw)

    assert result.startswith("# Jane Doe")
    assert parse_resume_markdown(result)["name"] == "Jane Doe"


@pytest.mark.parametrize(
    "heading, expected",
    [
        ("Experience", "WORK EXPERIENCE"),
        ("Internship Experience", "INTERNSHIPS"),
        ("Skills", "TECHNICAL SKILLS"),
        ("Career Objective", "PROFESSIONAL SUMMARY"),
        ("Academic Projects", "PROJECTS"),
        ("Awards", "ACHIEVEMENTS"),
        ("Certificates", "CERTIFICATIONS"),
    ],
)
def test_section_aliases_are_canonicalised(heading, expected):

    raw = f"# Jane Doe\njane@example.com\n### {heading}\n- Item"

    assert f"## {expected}" in normalize_resume_markdown(raw)


def test_empty_output_is_rejected():

    with pytest.raises(ValueError):
        normalize_resume_markdown("   ")


def _profile():

    from services.profile_service import new_profile

    profile = new_profile()
    profile.update({
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "target_role": "Developer",
        "technical_skills": "Python",
    })
    profile["education"][0].update({"degree": "B.Tech", "institution": "ABC College"})

    return profile


def test_generate_resume_returns_normalised_markdown(monkeypatch):

    monkeypatch.setattr(
        resume_service,
        "generate_text",
        lambda prompt, system_instruction: "```\n# Jane Doe\njane@example.com\n### Skills\n* Python\n```",
    )

    result = resume_service.generate_resume(_profile())

    assert result.startswith("# Jane Doe")
    assert "## TECHNICAL SKILLS" in result
    assert "- Python" in result


def test_generate_resume_rejects_unusable_output(monkeypatch):

    monkeypatch.setattr(
        resume_service,
        "generate_text",
        lambda prompt, system_instruction: "Sorry, I cannot help with that.",
    )

    with pytest.raises(AIServiceError):
        resume_service.generate_resume(_profile())


def test_prompt_contains_anti_fabrication_rules():

    from prompts.resume_prompts import RESUME_SYSTEM_INSTRUCTION, build_resume_prompt

    assert "Never invent" in RESUME_SYSTEM_INSTRUCTION
    assert "only the technologies" in RESUME_SYSTEM_INSTRUCTION

    prompt = build_resume_prompt(_profile())

    assert "Not provided" in prompt


def test_prompt_rejects_incomplete_profile():

    from prompts.resume_prompts import build_resume_prompt

    with pytest.raises(ValueError, match="complete your profile"):
        build_resume_prompt({"full_name": "Jane"})


def test_prompt_sends_cleaned_profile_without_ids():

    from prompts.resume_prompts import build_resume_prompt

    prompt = build_resume_prompt(_profile())

    assert '"id"' not in prompt
    assert "ABC College" in prompt
