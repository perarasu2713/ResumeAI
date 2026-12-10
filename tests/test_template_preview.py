"""Tests for the HTML template previews."""

from components.template_preview import TEMPLATE_CONFIG, render_resume_html
from services.resume_document import build_resume_document
from services.template_registry import TEMPLATES
from tests.fixtures_resume import SAMPLE_RESUME


def test_config_matches_registry():
    assert set(TEMPLATE_CONFIG) == set(TEMPLATES)


def test_each_template_has_scoped_styles():

    document = build_resume_document(SAMPLE_RESUME)

    for name in TEMPLATES:
        html = render_resume_html(document, name)
        scope = "rt-" + name.lower()

        assert f'class="rt {scope}-' in html
        assert "\n    .rt {" not in html


def test_preview_escapes_resume_text():

    html = render_resume_html(build_resume_document(SAMPLE_RESUME), "Professional")

    assert "Docker &lt;basic&gt;" in html
    assert "<basic>" not in html


def test_preview_contains_every_section():

    html = render_resume_html(build_resume_document(SAMPLE_RESUME), "Modern")

    for label in ["Summary", "Skills", "Internships", "Projects", "Education", "Certifications", "Languages"]:
        assert f">{label}</h4>" in html


def test_colour_override_changes_the_accent():

    document = build_resume_document(SAMPLE_RESUME)

    html = render_resume_html(document, "Professional", accent="#9f1239")

    assert "#9f1239" in html
    assert "#1e3a8a" not in html
