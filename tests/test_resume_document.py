"""Offline tests for the structured resume document model."""

from services.resume_document import (
    build_resume_document,
    contact_link,
    document_text,
    inline_to_markup,
    parse_section_blocks,
)
from tests.fixtures_resume import SAMPLE_RESUME


def _section(document, title):
    return next(s for s in document["sections"] if s["title"] == title)


def test_header_is_split_into_contact_items():

    document = build_resume_document(SAMPLE_RESUME)

    assert document["name"] == "Aarav Sharma"
    assert "aarav.sharma@example.com" in document["contact"]
    assert "github.com/aarav-example" in document["contact"]


def test_entries_have_title_subtitle_and_date():

    document = build_resume_document(SAMPLE_RESUME)
    entry = _section(document, "INTERNSHIPS")["items"][0]

    assert entry["type"] == "entry"
    assert entry["title"] == "Python Developer Intern"
    assert entry["subtitle"] == "Example Software Pvt Ltd"
    assert entry["date"] == "May 2026 - Jun 2026"
    assert len(entry["bullets"]) == 2


def test_entry_without_date_keeps_technologies_as_subtitle():

    entry = _section(build_resume_document(SAMPLE_RESUME), "PROJECTS")["items"][0]

    assert entry["date"] == ""
    assert entry["subtitle"] == "Python, Streamlit, SQLite"


def test_education_with_several_parts():

    entry = _section(build_resume_document(SAMPLE_RESUME), "EDUCATION")["items"][0]

    assert entry["subtitle"] == "Information Technology · ABC College of Engineering"
    assert entry["date"] == "2024 - 2028"
    assert entry["bullets"] == ["CGPA: 8.4"]


def test_skill_rows_are_detected():

    skills = _section(build_resume_document(SAMPLE_RESUME), "TECHNICAL SKILLS")["items"]

    assert [s["type"] for s in skills] == ["skill", "skill", "skill"]
    assert skills[0]["label"] == "Languages"
    assert skills[0]["value"] == "Python, Java, SQL"


def test_plain_bullets_and_text_blocks():

    blocks = parse_section_blocks("Intro sentence.\n- First\n- Second")

    assert [b["type"] for b in blocks] == ["text", "bullet", "bullet"]


def test_no_content_is_lost():

    text = " ".join(document_text(build_resume_document(SAMPLE_RESUME)))

    for phrase in ["Built REST API endpoints", "CGPA: 8.4", "Python for Everybody", "தமிழ்", "₹10,000"]:
        assert phrase in text


def test_inline_markup_escapes_html_and_converts_markdown():

    result = inline_to_markup("**Bold** and *italic* with <script> & [site](example.com)")

    assert "<b>Bold</b>" in result
    assert "<i>italic</i>" in result
    assert "&lt;script&gt;" in result
    assert "&amp;" in result
    assert '<a href="https://example.com">site</a>' in result


def test_contact_links():

    assert contact_link("jane@example.com") == "mailto:jane@example.com"
    assert contact_link("github.com/jane") == "https://github.com/jane"
    assert contact_link("Chennai, India") == ""
    assert contact_link("+91 98765 43210") == ""


# ---------- Regression tests from Day 1 manual QA ----------

def test_bold_bullet_with_pipes_is_an_entry_not_a_skill():
    """'- **Python for Everybody** | Coursera | 2025' once rendered as 'Python for Everybody: | Coursera'."""

    blocks = parse_section_blocks("- **Python for Everybody** | Coursera | 2025")

    assert blocks[0]["type"] == "entry"
    assert blocks[0]["title"] == "Python for Everybody"
    assert blocks[0]["subtitle"] == "Coursera"
    assert blocks[0]["date"] == "2025"


def test_skill_row_requires_a_colon():

    assert parse_section_blocks("- **Languages:** Python")[0]["type"] == "skill"
    assert parse_section_blocks("- **Languages**: Python")[0]["type"] == "skill"
    assert parse_section_blocks("- **Hackathon finalist** among 250 teams")[0]["type"] == "bullet"


def test_contact_links_are_displayed_without_scheme():

    from services.resume_document import display_contact

    assert display_contact("https://www.linkedin.com/in/jane/") == "linkedin.com/in/jane"
    assert display_contact("github.com/jane") == "github.com/jane"
    assert display_contact("+91 98765 43210") == "+91 98765 43210"
