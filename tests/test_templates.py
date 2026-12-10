
from services.template_service import (
    parse_resume_markdown,
    get_template_sections
)


SAMPLE_RESUME = """
# PERARASU M

Chennai, Tamil Nadu, India | email@example.com

---

### PROFESSIONAL SUMMARY

Aspiring Software Developer.

---

### TECHNICAL SKILLS

- Java
- Python
- React.js

---

### EDUCATION

B.Tech in Information Technology

St. Joseph's College of Engineering

---

### PROJECTS

Smart Personal Finance Tracker
"""


def test_parse_candidate_name():

    result = parse_resume_markdown(SAMPLE_RESUME)

    assert result["name"] == "PERARASU M"


def test_parse_contact_information():

    result = parse_resume_markdown(SAMPLE_RESUME)

    assert "email@example.com" in result["contact"]


def test_parse_resume_sections():

    result = parse_resume_markdown(SAMPLE_RESUME)

    assert "PROFESSIONAL SUMMARY" in result["sections"]

    assert "TECHNICAL SKILLS" in result["sections"]

    assert "EDUCATION" in result["sections"]

    assert "PROJECTS" in result["sections"]


def test_preserve_section_content():

    result = parse_resume_markdown(SAMPLE_RESUME)

    assert "Java" in result["sections"]["TECHNICAL SKILLS"]

    assert "Python" in result["sections"]["TECHNICAL SKILLS"]


def test_template_section_order():

    result = parse_resume_markdown(SAMPLE_RESUME)

    sections = get_template_sections(result)

    titles = [section["title"] for section in sections]

    assert titles == [
        "PROFESSIONAL SUMMARY",
        "TECHNICAL SKILLS",
        "EDUCATION",
        "PROJECTS"
    ]


def test_empty_resume():

    try:
        parse_resume_markdown("")

    except ValueError:
        assert True

    else:
        assert False, "Expected ValueError for empty resume."
