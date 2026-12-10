"""Offline tests for template definitions and section arrangement."""

import pytest

from services.resume_document import build_resume_document
from services.template_registry import (
    DEFAULT_TEMPLATE,
    TEMPLATES,
    arrange_sections,
    get_template,
)
from tests.fixtures_resume import SAMPLE_RESUME

REQUIRED_KEYS = {"description", "best_for", "layout", "font", "accent", "header_align", "heading_style", "ats", "section_order"}


def test_at_least_five_templates():
    assert len(TEMPLATES) >= 5


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_template_definitions_are_complete(name):

    template = TEMPLATES[name]

    assert REQUIRED_KEYS <= set(template)
    assert template["layout"] in {"single", "sidebar"}
    assert template["font"] in {"sans", "serif"}
    assert template["accent"].startswith("#")


def test_unknown_template_falls_back_to_default():
    assert get_template("Does not exist") is TEMPLATES[DEFAULT_TEMPLATE]


@pytest.mark.parametrize("name", list(TEMPLATES))
def test_no_section_is_lost_in_any_template(name):

    document = build_resume_document(SAMPLE_RESUME)
    main, sidebar = arrange_sections(document, name)

    assert sorted(s["title"] for s in main + sidebar) == sorted(s["title"] for s in document["sections"])


def test_technical_template_puts_projects_before_education():

    main, _ = arrange_sections(build_resume_document(SAMPLE_RESUME), "Technical")
    titles = [s["title"] for s in main]

    assert titles.index("PROJECTS") < titles.index("EDUCATION")


def test_modern_template_uses_sidebar():

    main, sidebar = arrange_sections(build_resume_document(SAMPLE_RESUME), "Modern")

    assert "TECHNICAL SKILLS" in [s["title"] for s in sidebar]
    assert "PROJECTS" in [s["title"] for s in main]


# ---------------- New templates (v1.8) ----------------

def test_ten_templates_with_categories():
    from services.template_registry import TEMPLATE_CATEGORIES
    assert len(TEMPLATES) >= 10
    assert all(t["category"] in TEMPLATE_CATEGORIES for t in TEMPLATES.values())
    assert {"Executive", "Fresh", "Elegant", "Creative", "Corporate"} <= set(TEMPLATES)


def test_new_templates_are_ats_friendly_single_column():
    for name in ["Executive", "Fresh", "Elegant", "Creative", "Corporate"]:
        assert TEMPLATES[name]["layout"] == "single" and TEMPLATES[name]["ats"] == "Excellent"


def test_tint_is_a_light_version_of_the_colour():
    from services.template_registry import tint
    assert tint("#1e3a8a", 0.1) == "#e8ebf3"
    assert tint("#000000", 0) == "#ffffff"


def test_band_and_tint_render_in_preview():
    from components.template_preview import render_resume_html
    from services.resume_document import build_resume_document
    from tests.fixtures_resume import SAMPLE_RESUME
    document = build_resume_document(SAMPLE_RESUME)
    executive = render_resume_html(document, "Executive")
    fresh = render_resume_html(document, "Fresh")
    assert "background:#1e3a8a; color:#fff" in executive
    assert "border-left:3px solid #0369a1" in fresh and "background:#" in fresh
    assert "text-transform:uppercase" in render_resume_html(document, "Corporate")


def test_band_follows_colour_theme_in_word():
    import io
    from docx import Document
    from services.docx_export import build_resume_docx
    from services.resume_document import build_resume_document
    from tests.fixtures_resume import SAMPLE_RESUME
    data = build_resume_docx(build_resume_document(SAMPLE_RESUME), "Creative", accent="#166534")
    xml = Document(io.BytesIO(data)).paragraphs[0]._p.xml
    assert 'w:fill="166534"' in xml
    # schema order: borders come before shading, shading before spacing
    assert xml.index("w:pBdr") < xml.index("w:shd") < xml.index("w:spacing")
