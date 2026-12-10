"""Tests for Phrase Library, Resume Examples and the Apply-Ready Kit (all offline)."""

import io
import zipfile

import pytest

from services.application_kit import (
    build_application_zip, checklist_text, kit_filename, readiness_checks, readiness_score, resume_pages,
)
from services.bullet_checker import analyze_resume
from services.content_library import (
    ROLES, add_items, add_line, best_role_for, placeholders, search_roles,
)
from services.pdf_export import build_resume_pdf, page_count
from services.profile_service import sample_profile
from services.resume_document import build_resume_document
from services.resume_examples import COVER_LETTERS, EXAMPLES, example_by_id, find_examples
from tests.fixtures_resume import SAMPLE_RESUME


# ---------------- Phrase Library ----------------

def test_every_role_has_complete_content():
    assert len(ROLES) >= 12
    for name, role in ROLES.items():
        assert len(role["summaries"]) >= 3, name
        assert len(role["bullets"]) >= 5, name
        assert set(role["skills"]) == {"technical_skills", "tools", "soft_skills"}, name


def test_phrases_never_contain_invented_numbers():
    """Every figure a user must supply is a [placeholder], never a made-up number."""
    import re
    for role in ROLES.values():
        for text in role["summaries"] + role["bullets"]:
            outside = re.sub(r"\[[^\]]+\]", "", text)
            assert not re.search(r"\d", outside.replace("WCAG", "")), text


@pytest.mark.parametrize("title, expected", [
    ("Junior Python Developer", "Python Developer"),
    ("Frontend Engineer", "Web Developer"),
    ("Data Analyst Intern", "Data Analyst"),
    ("Machine Learning Intern", "Data Scientist / ML Engineer"),
    ("HR Intern", "HR Executive"),
    ("Accounts Executive", "Accountant"),
])
def test_best_role_for_target_roles(title, expected):
    assert best_role_for(title) == expected


def test_search_filters_by_category_and_handles_no_match():
    assert search_roles("", "Finance") == ["Accountant"]
    assert search_roles("astronaut") == []
    assert best_role_for("") is not None and best_role_for("chef") is None


def test_add_line_and_items_avoid_duplicates():
    assert add_line("A\nB", "B") == ("A\nB", False)
    assert add_line("A", "C") == ("A\nC", True)
    assert add_items("Python, sql", ["SQL", "Docker"]) == ("Python, sql, Docker", ["Docker"])
    assert placeholders("Built [app] for [users]") == ["[app]", "[users]"]


# ---------------- Resume Examples ----------------

@pytest.mark.parametrize("example", EXAMPLES, ids=[e["id"] for e in EXAMPLES])
def test_examples_render_one_page_and_score_well(example):
    document = build_resume_document(example["resume"])
    assert page_count(build_resume_pdf(document, "Professional")) == 1
    assert analyze_resume(example["resume"])["overall"] >= 70
    assert "example.com" in example["resume"] and len(example["why"]) >= 3
    assert example["role"] in ROLES


def test_example_search_and_lookup():
    assert [e["id"] for e in find_examples("python")] == ["python-developer-intern"]
    assert len(find_examples("developer")) >= 3
    assert find_examples("", "Junior") and all(e["level"] == "Junior" for e in find_examples("", "Junior"))
    assert example_by_id("nope") is None
    assert all(c["role"] in ROLES and "Dear" in c["letter"] for c in COVER_LETTERS)


# ---------------- Apply-Ready Kit ----------------

LETTER = "Dear Hiring Manager,\n\n" + "I am excited to join Example Technologies as a developer. " * 18 + "\n\nSincerely,\nAarav"


def _status(checks):
    return {c["id"]: c["status"] for c in checks}


def test_ready_application_passes_core_checks():
    profile = sample_profile()
    checks = readiness_checks(profile, SAMPLE_RESUME, LETTER, profile["job_description"], pages=1)
    status = _status(checks)
    assert status["profile"] == status["resume"] == status["contact"] == status["length"] == "pass"
    assert status["placeholders"] == status["match"] == status["letter"] == "pass"
    assert readiness_score(checks) >= 85


def test_placeholders_and_missing_items_are_flagged():
    profile = sample_profile()
    checks = readiness_checks(profile, SAMPLE_RESUME + "\n- Built [feature] for [users]", "", "", pages=3)
    status = _status(checks)
    assert status["placeholders"] == "fail" and status["length"] == "warn"
    assert status["match"] == "warn" and status["letter"] == "warn"
    assert "[feature]" in next(c for c in checks if c["id"] == "placeholders")["detail"]


def test_empty_workspace_scores_low_and_points_to_fixes():
    checks = readiness_checks({}, "", "", "")
    assert readiness_score(checks) <= 30
    assert {c["fix_page"] for c in checks if c["status"] == "fail"} == {"Personal Information", "Resume Builder"}


def test_letter_must_mention_company():
    profile = sample_profile()
    letter = LETTER.replace("Example Technologies", "another company")
    check = next(c for c in readiness_checks(profile, SAMPLE_RESUME, letter, "") if c["id"] == "letter")
    assert check["status"] == "warn" and "does not mention" in check["detail"]


def test_zip_contains_every_document():
    profile = sample_profile()
    data, names = build_application_zip(profile, SAMPLE_RESUME, LETTER, "Modern", "#0f766e", profile["job_description"])
    archive = zipfile.ZipFile(io.BytesIO(data))
    assert archive.testzip() is None
    assert set(names) == set(archive.namelist())
    assert {"Aarav_Sharma_Resume.pdf", "Aarav_Sharma_Resume.docx", "Aarav_Sharma_Resume.txt",
            "Portfolio_Website/index.html", "Application_Checklist.txt"} <= set(names)
    assert any(n.startswith("Aarav_Sharma_Cover_Letter") and n.endswith(".pdf") for n in names)
    assert archive.read("Aarav_Sharma_Resume.pdf").startswith(b"%PDF")
    checklist = archive.read("Application_Checklist.txt").decode()
    assert "Readiness:" in checklist and "JOB DESCRIPTION" in checklist and "not official ATS" in checklist


def test_zip_without_letter_and_filename():
    data, names = build_application_zip(sample_profile(), SAMPLE_RESUME)
    assert not any("Cover_Letter" in n for n in names)
    assert kit_filename(sample_profile()) == "Aarav_Sharma_Example_Technologies_Kit.zip"
    assert resume_pages("") is None and resume_pages(SAMPLE_RESUME) == 1
    assert "[ ]" in checklist_text(readiness_checks({}, "", "", ""), {})


# ---------------- Pages ----------------

def _app(page, **state):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("app.py", default_timeout=40)
    app.session_state["nav_page"] = page
    app.session_state["user_profile"] = sample_profile()
    for key, value in state.items():
        app.session_state[key] = value
    app.run()
    assert not app.exception, app.exception
    return app


def test_phrase_library_adds_bullet_summary_skills_and_undoes():
    app = _app("Phrase Library")
    profile = app.session_state["user_profile"]
    entry_id = profile["experience"][0]["id"]
    role = "Python Developer"

    app.button(key=f"phrase_bul_{role}_0").click().run()
    profile = app.session_state["user_profile"]
    assert ROLES[role]["bullets"][0] in profile["experience"][0]["highlights"]
    assert profile["experience"][0]["id"] == entry_id

    app.button(key="phrase_undo_btn").click().run()
    assert ROLES[role]["bullets"][0] not in app.session_state["user_profile"]["experience"][0]["highlights"]

    app.button(key=f"phrase_sum_{role}_0").click().run()
    assert app.session_state["user_profile"]["summary"] == ROLES[role]["summaries"][0]
    assert not app.exception


def test_phrase_library_skill_pills_add_only_new_skills():
    app = _app("Phrase Library")
    pills = app.session_state
    pills["phrase_sk_Python Developer_tools"] = ["Docker"]
    app.run()
    app.button(key="phrase_sk_add_Python Developer_tools").click().run()
    assert "Docker" in app.session_state["user_profile"]["tools"]
    tools = [t.strip() for t in app.session_state["user_profile"]["tools"].split(",")]
    assert tools.count("Git") == 1 and tools.count("Docker") == 1


def test_resume_examples_gallery_and_viewer():
    app = _app("Resume Examples")
    app.button(key="example_view_data-analyst-entry").click().run()
    assert app.session_state["example_open"] == "data-analyst-entry"
    labels = [b.proto.label for b in app.get("download_button")]
    assert labels == ["PDF", "Word"]
    app.button(key="example_phrases").click().run()
    assert app.session_state["nav_page"] == "Phrase Library"
    assert not app.exception


def test_apply_kit_download_and_log_application():
    app = _app("Apply-Ready Kit", generated_resume=SAMPLE_RESUME, generated_cover_letter=LETTER)
    assert [b.proto.label for b in app.get("download_button")] == ["Download application kit (.zip)"]
    app.button(key="kit_log").click().run()
    jobs = app.session_state["tracked_jobs"]
    assert len(jobs) == 1 and jobs[0]["stage"] == "Applied" and jobs[0]["company"] == "Example Technologies"
    app.button(key="kit_log").click().run()
    assert len(app.session_state["tracked_jobs"]) == 1


def test_apply_kit_without_resume_points_to_builder():
    app = _app("Apply-Ready Kit")
    app.button(key="kit_go_resume").click().run()
    assert app.session_state["nav_page"] == "Resume Builder"
