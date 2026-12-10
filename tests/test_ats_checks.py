"""Offline tests for the rule-based resume checks."""

from services.ats_checks import (
    bullet_lines,
    category_scores,
    find_sections,
    overall_score,
    run_checks,
)
from services.docx_export import build_resume_text
from services.resume_document import build_resume_document
from tests.fixtures_resume import SAMPLE_RESUME

WEAK_RESUME = """John
I am a hard worker responsible for various tasks etc.
Skills: typing
 /ne  /gtb 
"""


def _by_id(checks):
    return {c["id"]: c for c in checks}


def test_good_resume_passes_readability_and_content():

    text = build_resume_text(build_resume_document(SAMPLE_RESUME))
    checks = _by_id(run_checks(text, pages=1))

    for check_id in ["email", "phone", "links", "sections", "artifacts", "pages", "summary", "projects_or_experience"]:
        assert checks[check_id]["status"] == "pass", check_id


def test_weak_resume_fails_core_checks():

    checks = _by_id(run_checks(WEAK_RESUME))

    assert checks["email"]["status"] == "fail"
    assert checks["sections"]["status"] == "fail"
    assert checks["bullets"]["status"] == "fail"
    assert checks["weak_phrases"]["status"] == "warn"
    assert "'responsible for'" in checks["weak_phrases"]["detail"]


def test_icon_artifacts_are_detected():

    checks = _by_id(run_checks(WEAK_RESUME))

    assert checks["artifacts"]["status"] in {"warn", "fail"}
    assert "icons" in checks["artifacts"]["detail"]


def test_first_person_pronouns_are_flagged():

    checks = _by_id(run_checks("I built my app. I tested my code. I deployed it myself."))

    assert checks["pronouns"]["status"] == "warn"


def test_short_list_items_do_not_count_as_achievements():

    text = "EXPERIENCE\n- Built a REST API for 200 users in Flask\n- English (Fluent)\n- Tamil (Native)"
    checks = _by_id(run_checks(text))

    assert checks["action_verbs"]["detail"].startswith("100%")


def test_numbers_check_reads_measurable_bullets():

    text = "EXPERIENCE\n- Reduced report time by 40% using SQL views\n- Designed the database schema for the library"
    checks = _by_id(run_checks(text))

    assert checks["numbers"]["detail"].startswith("50%")


def test_long_resumes_are_flagged_by_pages():

    assert _by_id(run_checks("text", pages=3))["pages"]["status"] == "warn"


def test_pages_check_skipped_when_unknown():

    assert "pages" not in _by_id(run_checks("text", pages=None))


def test_section_detection():

    text = "PROFESSIONAL SUMMARY\nx\nTECHNICAL SKILLS\ny\nWork Experience\nz\nEducation\nw\nAcademic Projects\nv"

    assert find_sections(text) == {"summary", "skills", "experience", "education", "projects"}


def test_bullet_detection():

    assert bullet_lines("- one\n• two\n3) three\nplain line") == ["one", "two", "three"]


def test_scores_are_bounded_and_deterministic():

    text = build_resume_text(build_resume_document(SAMPLE_RESUME))
    first = run_checks(text)
    second = run_checks(text)

    assert first == second
    for value in category_scores(first).values():
        assert 0 <= value <= 100
    assert 0 <= overall_score(first, 100) <= 100
    assert overall_score(first, 100) > overall_score(first, 0)
