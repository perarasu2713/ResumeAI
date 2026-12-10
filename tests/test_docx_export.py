"""Offline tests for Word (.docx) and plain-text export."""

import io
import zipfile

import pytest
from docx import Document

from services.docx_export import build_cover_letter_docx, build_resume_docx, build_resume_text
from services.resume_document import build_resume_document
from services.template_registry import TEMPLATES
from tests.fixtures_resume import SAMPLE_RESUME


def _all_text(docx_bytes):
    doc = Document(io.BytesIO(docx_bytes))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.extend(p.text for p in cell.paragraphs)
    return "\n".join(parts), doc


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_every_template_exports_complete_docx(name):

    data = build_resume_docx(build_resume_document(SAMPLE_RESUME), name)
    text, doc = _all_text(data)

    assert zipfile.is_zipfile(io.BytesIO(data))
    assert "aarav sharma" in text.lower(), f"{name}: missing the name"

    for phrase in ["Built REST API endpoints", "Python for Everybody", "CGPA: 8.4", "தமிழ்", "₹10,000", "Docker <basic>"]:
        assert phrase in text, f"{name}: missing {phrase!r}"
    assert doc.core_properties.title == "Aarav Sharma - Resume"


def test_modern_template_uses_a_sidebar_table():

    _, doc = _all_text(build_resume_docx(build_resume_document(SAMPLE_RESUME), "Modern"))

    assert len(doc.tables) == 1
    assert "Skills".upper() in doc.tables[0].rows[0].cells[0].text


def test_single_column_templates_use_no_tables():

    _, doc = _all_text(build_resume_docx(build_resume_document(SAMPLE_RESUME), "Professional"))

    assert doc.tables == []


def test_colour_override_is_applied():

    data = build_resume_docx(build_resume_document(SAMPLE_RESUME), "Professional", accent="#9f1239")
    xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()

    assert "9F1239" in xml.upper()
    assert "1E3A8A" not in xml.upper()


def test_profile_links_are_hyperlinks():

    data = build_resume_docx(build_resume_document(SAMPLE_RESUME), "Professional")
    rels = zipfile.ZipFile(io.BytesIO(data)).read("word/_rels/document.xml.rels").decode()

    assert "https://github.com/aarav-example" in rels
    assert "mailto:aarav.sharma@example.com" in rels


def test_cover_letter_docx_has_letterhead_and_paragraphs():

    letter = "**Aarav Sharma**  \nChennai | aarav@example.com\n\nDear Hiring Manager,\n\nI am applying.\n\nSincerely,  \nAarav Sharma"
    text, doc = _all_text(build_cover_letter_docx(letter, "Classic", "Aarav Sharma"))

    assert doc.paragraphs[0].text == "Aarav Sharma"
    assert "Dear Hiring Manager," in text
    assert "**" not in text


def test_empty_cover_letter_docx_is_rejected():

    with pytest.raises(ValueError):
        build_cover_letter_docx("  ")


def test_plain_text_resume_has_no_markdown():

    text = build_resume_text(build_resume_document(SAMPLE_RESUME))

    assert text.startswith("AARAV SHARMA")
    assert "**" not in text
    assert "- Built REST API endpoints" in text
    assert "github.com/aarav-example" in text and "https://" not in text
