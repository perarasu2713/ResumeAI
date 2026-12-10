"""
Offline tests for PDF export.

Each test reads the generated PDF back with pypdf, the same way an
ATS extracts text, to prove nothing is lost and text is selectable.
"""

import io
import re

import pytest
from pypdf import PdfReader

from services.pdf_export import build_cover_letter_pdf, build_resume_pdf, make_safe
from services.resume_document import build_resume_document
from services.template_registry import TEMPLATES
from tests.fixtures_resume import SAMPLE_RESUME, long_resume


def _text(pdf_bytes):
    reader = PdfReader(io.BytesIO(pdf_bytes))
    text = " ".join(page.extract_text() for page in reader.pages)
    return re.sub(r"\s+", " ", text), reader


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_every_template_produces_a_valid_pdf_with_all_content(name):

    pdf = build_resume_pdf(build_resume_document(SAMPLE_RESUME), name)

    assert pdf.startswith(b"%PDF")

    text, reader = _text(pdf)

    assert len(reader.pages) == 1
    assert "aarav sharma" in text.lower(), f"{name}: missing the name"

    for phrase in ["Built REST API endpoints", "Python for Everybody", "CGPA: 8.4", "Smart Expense Tracker", "May 2026 - Jun 2026"]:
        assert phrase in text, f"{name}: missing {phrase!r}"


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_special_characters_survive(name):

    text, _ = _text(build_resume_pdf(build_resume_document(SAMPLE_RESUME), name))

    assert "Joseph’s" in text or "Joseph's" in text
    assert "Docker <basic>" in text
    assert "Python & SQL" in text


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_long_resume_flows_onto_more_pages_without_loss(name):

    pdf = build_resume_pdf(build_resume_document(long_resume()), name)
    text, reader = _text(pdf)

    assert len(reader.pages) >= 2
    assert "Implemented feature 3 of project 11" in text
    assert "Python for Everybody" in text


def test_pdf_metadata_is_set():

    _, reader = _text(build_resume_pdf(build_resume_document(SAMPLE_RESUME), "Professional"))

    assert reader.metadata.title == "Aarav Sharma - Resume"
    assert reader.metadata.creator == "ResumeAI"


def test_profile_links_are_clickable():

    _, reader = _text(build_resume_pdf(build_resume_document(SAMPLE_RESUME), "Professional"))
    annotations = reader.pages[0].get("/Annots") or []
    uris = [a.get_object()["/A"]["/URI"] for a in annotations if "/A" in a.get_object()]

    assert "https://github.com/aarav-example" in uris
    assert "mailto:aarav.sharma@example.com" in uris


def test_unsupported_characters_are_replaced_not_dropped():

    supported = {ord(c) for c in "abc Rs."}

    assert make_safe("a₹b", supported) == "aRs.b"
    assert make_safe("é", supported) in {"e", "?"}


def test_cover_letter_pdf_keeps_paragraphs_and_lines():

    letter = "**Aarav Sharma**  \nChennai\n\nDear Hiring Manager,\n\nI am applying for the role.\n\nSincerely,  \nAarav Sharma"

    text, reader = _text(build_cover_letter_pdf(letter, "Professional", "Aarav Sharma"))

    assert len(reader.pages) == 1
    assert "Dear Hiring Manager" in text
    assert "I am applying for the role." in text
    assert reader.metadata.title == "Aarav Sharma - Cover Letter"


def test_empty_cover_letter_is_rejected():

    with pytest.raises(ValueError):
        build_cover_letter_pdf("   ")


def test_smart_fit_saves_a_nearly_empty_last_page():
    """A resume that just spills onto page 2 is tightened to one page."""

    from services.pdf_export import page_count

    for projects in range(1, 12):
        document = build_resume_document(long_resume(projects))
        unfitted = page_count(build_resume_pdf(document, "Professional", fit=False))

        if unfitted == 2:
            break

    fitted = build_resume_pdf(document, "Professional")
    text, reader = _text(fitted)

    assert len(reader.pages) == 1
    assert f"Implemented feature 3 of project {projects - 1}" in text


def test_smart_fit_never_removes_content_from_full_resumes():

    document = build_resume_document(long_resume(12))
    fitted, _ = _text(build_resume_pdf(document, "Professional"))
    unfitted, _ = _text(build_resume_pdf(document, "Professional", fit=False))

    assert fitted == unfitted or "Implemented feature 3 of project 11" in fitted


def test_compact_certification_entry_in_pdf():

    resume = SAMPLE_RESUME.replace(
        "- Python for Everybody – Coursera (2025)",
        "- **Python for Everybody** | Coursera | 2025",
    )

    text, _ = _text(build_resume_pdf(build_resume_document(resume), "Professional"))

    assert "Python for Everybody:" not in text
    assert "| Coursera" not in text
    assert "Coursera" in text
