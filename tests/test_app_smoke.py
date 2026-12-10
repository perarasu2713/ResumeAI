"""
Smoke test: every page renders without an exception.

Uses Streamlit's built-in AppTest, which runs app.py headlessly.
No AI calls are made because no buttons are clicked.
"""

import pytest
from streamlit.testing.v1 import AppTest

from components.sidebar import PAGES


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_errors(page):

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = page
    app.run()

    assert not app.exception, f"{page} raised: {app.exception}"


def test_dashboard_reflects_saved_profile():

    app = AppTest.from_file("app.py", default_timeout=30)
    from services.profile_service import sample_profile

    app.session_state["user_profile"] = sample_profile()
    app.run()

    assert not app.exception
    assert any("Aarav" in element.proto.body for element in app.get("html"))


def test_profile_editor_autosaves_typed_values():

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = "Personal Information"
    app.run()

    app.text_input(key="pf__full_name").input("Jane Doe").run()

    assert not app.exception
    assert app.session_state["user_profile"]["full_name"] == "Jane Doe"


def test_profile_editor_adds_and_removes_projects():

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = "Personal Information"
    app.run()

    before = len(app.session_state["user_profile"]["projects"])
    app.button(key="pf__projects__add").click().run()

    assert len(app.session_state["user_profile"]["projects"]) == before + 1

    entry_id = app.session_state["user_profile"]["projects"][-1]["id"]
    app.button(key=f"pf__projects__{entry_id}__remove").click().run()

    assert len(app.session_state["user_profile"]["projects"]) == before
    assert not app.exception


def test_ai_pages_ask_for_profile_when_incomplete():

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = "Resume Builder"
    app.run()

    assert not app.exception
    assert any("Complete your career profile" in element.proto.body for element in app.get("html"))


def _with_resume(page):

    from services.profile_service import sample_profile
    from tests.fixtures_resume import SAMPLE_RESUME

    app = AppTest.from_file("app.py", default_timeout=60)
    app.session_state["nav_page"] = page
    app.session_state["user_profile"] = sample_profile()
    app.session_state["generated_resume"] = SAMPLE_RESUME
    app.session_state["generated_cover_letter"] = "Dear Hiring Manager,\n\nI am applying.\n\nSincerely,\nAarav"
    app.run()

    return app


def test_templates_page_switches_template():

    app = _with_resume("Templates")

    assert not app.exception
    app.button(key="tpl_Modern").click().run()

    assert app.session_state["selected_template"] == "Modern"
    assert not app.exception


def test_export_page_renders_with_documents():

    app = _with_resume("Export Documents")

    assert not app.exception


def test_resume_editor_saves_valid_changes_and_rejects_broken_ones():

    app = _with_resume("Resume Builder")

    edited = app.session_state["generated_resume"].replace("Aarav Sharma", "Aarav K Sharma", 1)
    app.text_area(key="resume_editor").input(edited).run()
    app.button(key="resume_save_edit").click().run()

    assert not app.exception
    assert app.session_state["generated_resume"].startswith("# Aarav K Sharma")

    app.text_area(key="resume_editor").input("no structure at all").run()
    app.button(key="resume_save_edit").click().run()

    assert app.session_state["generated_resume"].startswith("# Aarav K Sharma")


def test_cover_letter_page_shows_letter_and_downloads():

    app = _with_resume("Cover Letter")

    assert not app.exception
    labels = [b.label for b in app.get("download_button")]
    assert {"Download PDF", "Download Word", "Download text"} <= set(labels)


def test_skills_page_renders_saved_analysis():

    from tests.test_reports_and_writer import ANALYSIS

    app = _with_resume("AI Skill Suggestions")
    app.session_state["skill_analysis"] = ANALYSIS
    app.run()

    assert not app.exception
    assert any("Docker" in element.proto.body for element in app.get("html"))


def test_ai_writer_accept_updates_the_entry():

    from services.profile_service import sample_profile

    app = AppTest.from_file("app.py", default_timeout=60)
    profile = sample_profile()
    entry_id = profile["projects"][0]["id"]

    app.session_state["nav_page"] = "Personal Information"
    app.session_state["user_profile"] = profile
    app.session_state[f"pf_suggest_{entry_id}"] = ["Engineered an expense tracker in Streamlit"]
    app.run()

    app.button(key=f"pf__projects__{entry_id}__accept").click().run()

    assert not app.exception
    updated = app.session_state["user_profile"]["projects"][0]["highlights"]
    assert updated == "Engineered an expense tracker in Streamlit"


def test_templates_page_offers_three_formats():

    app = _with_resume("Templates")

    labels = [b.label for b in app.get("download_button")]
    assert {"Download PDF", "Download Word (.docx)", "Download plain text (.txt)"} <= set(labels)


def test_ats_page_renders_full_review(monkeypatch):

    import json
    from services import ats_service
    from tests.test_ats_service import PANEL_RESPONSE

    monkeypatch.setattr(ats_service, "generate_text", lambda prompt, system_instruction: json.dumps(PANEL_RESPONSE))

    app = _with_resume("ATS Resume Analyzer")
    from services.docx_export import build_resume_text
    from services.resume_document import build_resume_document
    from tests.fixtures_resume import SAMPLE_RESUME

    app.session_state["ats_analysis"] = ats_service.analyze_resume(
        build_resume_text(build_resume_document(SAMPLE_RESUME)), "Python SQL Docker", pages=1
    )
    app.run()

    assert not app.exception
    bodies = " ".join(element.proto.body for element in app.get("html"))
    assert "Resume score" in bodies
    assert "Hiring manager" in bodies


def test_ats_page_handles_old_saved_review():

    app = _with_resume("ATS Resume Analyzer")
    app.session_state["ats_analysis"] = {"match_percentage": 50, "matched_keywords": [], "missing_keywords": []}
    app.run()

    assert not app.exception
