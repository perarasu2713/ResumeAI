"""Tests for the no-AI tools: Resume Checker, Job Match, Version History, Calendar and Portfolio Website."""

from datetime import date, datetime

import pytest

from services.bullet_checker import analyze_bullet, analyze_resume, extract_bullets
from services.job_match import find_skills, job_requirements, match_job
from services.job_tracker import calendar_events, from_csv, group_events, move_to_stage, new_job, to_csv, to_ics
from services.portfolio_export import build_portfolio_html, safe_url
from services.profile_service import sample_profile
from services.version_history import (
    MAX_VERSIONS, add_version, diff_lines, diff_summary, new_version, versions_from_json, versions_to_json,
)


# ---------------- Resume Checker ----------------

def test_strong_bullet_scores_full_marks():
    result = analyze_bullet("Built a Flask REST API used by 40 students every week")
    assert result["score"] == 100 and result["grade"] == "Strong" and not result["issues"]


def test_weak_bullet_lists_each_problem():
    codes = {i["code"] for i in analyze_bullet("Responsible for testing my app")["issues"]}
    assert {"weak_verb", "no_metric", "too_short", "pronoun"} <= codes


def test_passive_cliche_and_length_are_detected():
    codes = {i["code"] for i in analyze_bullet(
        "Was a hardworking member and the dashboard was built quickly for the team using Python and many other "
        "tools that the company used every single day across several different departments in the office"
    )["issues"]}
    assert {"passive", "cliche", "too_long"} <= codes


def test_extract_bullets_skips_skill_rows_and_markup():
    text = "## SKILLS\n- Languages: Python, SQL\n## PROJECTS\n- **Built** a tracker\n• Designed a schema\n1. Tested the API"
    assert extract_bullets(text) == ["Built a tracker", "Designed a schema", "Tested the API"]


def test_resume_summary_counts_repeated_verbs_and_cliches():
    text = "\n".join(["- Built a web app for 20 users"] * 3 + ["- Passionate developer who worked on things"])
    result = analyze_resume(text)
    assert result["bullet_count"] == 4
    assert result["repeated_verbs"] == [("Built", 3)]
    assert "passionate" in result["cliches"]
    assert result["metric_share"] == 75


def test_empty_resume_is_safe():
    assert analyze_resume("")["overall"] == 0


# ---------------- Job Match ----------------

def test_find_skills_handles_aliases_and_ambiguous_words():
    assert find_skills("Experience with ReactJS, nodejs, k8s and C++") == ["C++", "React", "Node.js", "Kubernetes"]
    assert find_skills("We rest on weekends; the node of a graph; express ideas") == []
    assert "Java" in find_skills("Java") and "Java" not in find_skills("JavaScript")


def test_required_and_preferred_are_split_by_sentence():
    required, preferred = job_requirements(
        "Requirements: Python and SQL. Nice to have: Docker, AWS.\nResponsibilities: build REST APIs."
    )
    assert set(required) == {"Python", "SQL", "REST APIs"}
    assert set(preferred) == {"Docker", "AWS"}


def test_match_job_scores_and_finds_gaps():
    report = match_job(sample_profile()["job_description"], sample_profile())
    assert report["missing_required"] == []
    assert "Docker" in report["missing_preferred"]
    assert 80 <= report["score"] < 100


def test_match_job_flags_skills_missing_from_resume():
    report = match_job("Required: Python and Flask.", sample_profile(), resume_text="- Built apps in Python")
    assert report["not_in_resume"] == ["Flask"]


def test_match_job_notes_and_validation():
    assert any("2+ years" in n for n in match_job("Need 2+ years of Python. B.Tech required.", sample_profile())["notes"])
    with pytest.raises(ValueError):
        match_job("  ", sample_profile())


# ---------------- Version History ----------------

def test_versions_are_newest_first_and_capped():
    versions = []
    for number in range(MAX_VERSIONS + 3):
        versions = add_version(versions, new_version(f"v{number}", resume=f"Resume {number}"))
    assert len(versions) == MAX_VERSIONS and versions[0]["name"] == f"v{MAX_VERSIONS + 2}"


def test_new_version_needs_content_and_gets_default_name():
    with pytest.raises(ValueError):
        new_version("x")
    assert new_version("", resume="R", now=datetime(2026, 12, 10, 9, 5))["name"] == "Version 10 Dec 09:05"


def test_diff_marks_added_and_removed_lines():
    diff = diff_lines("# Name\n- Built A\n- Kept", "# Name\n- Built B\n- Kept")
    assert ("removed", "- Built A") in diff and ("added", "- Built B") in diff
    assert diff_summary(diff) == {"added": 1, "removed": 1}


def test_versions_json_round_trip_and_validation():
    versions = [new_version("Zoho", resume="Resume text", template="Modern", accent="#0f766e")]
    assert versions_from_json(versions_to_json(versions))[0]["template"] == "Modern"
    with pytest.raises(ValueError):
        versions_from_json('{"type": "other"}')
    with pytest.raises(ValueError):
        versions_from_json("not json")


# ---------------- Calendar ----------------

def _jobs():
    saved = new_job(company="Zoho", title="Intern", deadline="2026-12-20")
    applied = move_to_stage(new_job(company="TCS", title="SE"), "Applied", today=date(2026, 12, 1))
    interview = dict(new_job(company="Infosys, Ltd", title="Dev; Intern", interview_on="2026-12-11"), stage="Interview")
    rejected = dict(new_job(company="Old", title="Gone", follow_up_on="2026-12-01", deadline="2026-12-02"), stage="Rejected")
    return [saved, applied, interview, rejected]


def test_calendar_events_only_relevant_dates():
    kinds = [(e["company"], e["kind"]) for e in calendar_events(_jobs())]
    assert kinds == [("TCS", "Follow up"), ("Infosys, Ltd", "Interview"), ("Zoho", "Application deadline")]


def test_events_grouped_into_agenda():
    groups = group_events(calendar_events(_jobs()), today=date(2026, 12, 10))
    assert [e["company"] for e in groups["Overdue"]] == ["TCS"]
    assert [e["company"] for e in groups["Next 7 days"]] == ["Infosys, Ltd"]
    assert [e["company"] for e in groups["Later"]] == ["Zoho"]


def test_ics_is_valid_and_escaped():
    ics = to_ics(calendar_events(_jobs()), now=datetime(2026, 12, 10, 8, 0))
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    assert ics.count("BEGIN:VEVENT") == 3
    assert "DTSTART;VALUE=DATE:20261211" in ics and "DTEND;VALUE=DATE:20261212" in ics
    assert r"Infosys\, Ltd – Dev\; Intern" in ics


def test_new_dates_survive_csv_round_trip():
    job = new_job(company="A", title="B", interview_on="15/12/2026", deadline="2026-12-20")
    restored = from_csv(to_csv([job]))[0]
    assert restored["interview_on"] == "2026-12-15" and restored["deadline"] == "2026-12-20"


# ---------------- Portfolio Website ----------------

def test_portfolio_contains_profile_and_is_safe():
    profile = sample_profile()
    profile["summary"] = "<script>alert(1)</script> Student developer"
    profile["github"] = "javascript:alert(1)"
    html = build_portfolio_html(profile, "#0f766e")

    assert html.startswith("<!DOCTYPE html>")
    assert "Aarav Sharma" in html and "Smart Expense Tracker" in html and "Python for Everybody" in html
    assert "<script>" not in html and "javascript:" not in html
    assert "--accent: #0f766e" in html
    assert "98765" not in html  # phone number is never published


def test_portfolio_rejects_bad_colour_and_skips_empty_sections():
    html = build_portfolio_html({"full_name": "Jane Doe"}, "red;}</style>")
    assert "--accent: #4f46e5" in html
    assert 'id="projects"' not in html and "JD" in html


def test_safe_url():
    assert safe_url("github.com/jane") == "https://github.com/jane"
    assert safe_url("https://x.dev") == "https://x.dev"
    assert safe_url("javascript:alert(1)") == "" and safe_url("data:text/html,x") == ""


# ---------------- Pages ----------------

def _app(page, **state):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = page
    app.session_state["user_profile"] = sample_profile()
    for key, value in state.items():
        app.session_state[key] = value
    app.run()
    assert not app.exception, app.exception
    return app


def _html(app):
    return " ".join(element.proto.body for element in app.get("html"))


def test_resume_checker_page_grades_generated_resume():
    from tests.fixtures_resume import SAMPLE_RESUME
    app = _app("Resume Checker", generated_resume=SAMPLE_RESUME)
    assert "Content score" in _html(app)


def test_job_match_page_shows_report():
    app = _app("Job Match")
    assert "Match score" in _html(app)


def test_version_history_save_and_restore():
    app = _app("Version History", generated_resume="# Aarav\n- Built A", generated_cover_letter="Dear team")
    app.button(key="version_save").click().run()
    versions = app.session_state["doc_versions"]
    assert len(versions) == 1 and versions[0]["resume"] == "# Aarav\n- Built A"

    app.session_state["generated_resume"] = "# Aarav\n- Built B"
    app.run()
    app.button(key=f"restore_{versions[0]['id']}").click().run()
    assert app.session_state["generated_resume"] == "# Aarav\n- Built A"
    assert not app.exception


def test_job_tracker_calendar_tab_renders():
    jobs = [dict(new_job(company="Zoho", title="Intern", interview_on="2099-01-05"), stage="Interview")]
    app = _app("Job Tracker", tracked_jobs=jobs)
    assert "Interview" in _html(app) and "Zoho" in _html(app)


def test_portfolio_page_renders_preview():
    app = _app("Portfolio Website")
    download = [b for b in app.get("download_button") if "index.html" in str(b.proto)]
    assert download, "website download button missing"


def test_checker_ignores_languages_skills_certifications_and_education():
    from tests.fixtures_resume import SAMPLE_RESUME
    bullets = extract_bullets(SAMPLE_RESUME)
    assert "English (Fluent)" not in bullets and "CGPA: 8.4" not in bullets
    assert not any("Coursera" in b for b in bullets)
    assert "Built a web app to record and categorise daily expenses" in bullets
    plain = "EXPERIENCE\n- Built an API\nLANGUAGES\n- English (Fluent)\nPROJECTS\n• Designed a schema"
    assert extract_bullets(plain) == ["Built an API", "Designed a schema"]
