"""Tests for the Pro features: interview coach, job tracker, career messages, keyword highlighter."""

import json
from datetime import date

import pytest

from services import career_messages_service, interview_service
from services.ai_errors import AIServiceError
from services.json_utils import bounded_int, parse_json_object, text_list
from services.job_tracker import (
    STAGES, due_follow_ups, from_csv, move_to_stage, new_job,
    normalize_job, pipeline_counts, response_rate, to_csv,
)
from services.keyword_highlight import highlight_html, keyword_spans
from services.profile_service import sample_profile


# ---------------- json_utils ----------------

def test_parse_json_object_handles_fences_and_slips():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('{"a": [1, 2,], }')["a"] == [1, 2]


def test_parse_json_object_rejects_non_objects():
    with pytest.raises(AIServiceError):
        parse_json_object("[1, 2, 3]")


def test_text_list_and_bounded_int():
    assert text_list(["a", " ", None, "b", "c"], 2) == ["a", "b"]
    assert text_list("not a list") == []
    assert bounded_int("50", 1, 10) == 10
    assert bounded_int("x", 1, 10, 5) == 5


# ---------------- interview coach ----------------

QUESTIONS = json.dumps({"questions": [
    {"question": "Tell me about a project.", "type": "Behavioral", "why_asked": "Ownership", "talking_points": ["ResumeAI"]},
    {"question": "Explain REST.", "type": "Odd type"},
    {"question": "  "},
]})


def test_parse_questions_cleans_types_and_skips_blanks():
    questions = interview_service.parse_questions(QUESTIONS)
    assert len(questions) == 2
    assert questions[1]["type"] == "Behavioral"
    assert questions[0]["talking_points"] == ["ResumeAI"]


def test_generate_questions_limits_count(monkeypatch):
    seen = {}

    def fake(prompt, system_instruction):
        seen["prompt"] = prompt
        return QUESTIONS

    monkeypatch.setattr(interview_service, "generate_text", fake)
    result = interview_service.generate_questions(sample_profile(), "Python role", ["Technical"], 1)
    assert len(result) <= 3
    assert "Technical" in seen["prompt"]


def test_feedback_scores_are_clamped_and_averaged():
    feedback = interview_service.parse_feedback(json.dumps({
        "scores": {"structure": 15, "relevance": 8, "specificity": "6", "clarity": 0},
        "star": {"situation": True, "task": "yes", "action": False},
        "improved_answer": "Better answer",
    }))
    assert feedback["scores"] == {"structure": 10, "relevance": 8, "specificity": 6, "clarity": 1}
    assert feedback["overall"] == 62
    assert feedback["star"] == {"situation": True, "task": True, "action": False, "result": False}


def test_evaluate_answer_requires_real_answer():
    with pytest.raises(ValueError):
        interview_service.evaluate_answer(sample_profile(), "", "Q?", "Too short")


def test_interview_prompt_forbids_invented_facts():
    from prompts.interview_prompts import INTERVIEW_SYSTEM_INSTRUCTION
    assert "invent" in INTERVIEW_SYSTEM_INSTRUCTION.lower()


# ---------------- job tracker ----------------

def test_new_job_defaults_and_normalize():
    job = new_job(company=" Zoho ", title="Intern", stage="Unknown", excitement=9, applied_on="05/12/2026")
    assert job["company"] == "Zoho"
    assert job["stage"] == "Saved"
    assert job["excitement"] == 5
    assert job["applied_on"] == "2026-12-05"


def test_move_to_applied_sets_dates_once():
    job = move_to_stage(new_job(company="A", title="B"), "Applied", today=date(2026, 12, 1))
    assert job["applied_on"] == "2026-12-01"
    assert job["follow_up_on"] == "2026-12-08"
    again = move_to_stage(job, "Applied", today=date(2026, 12, 9))
    assert again["applied_on"] == "2026-12-01"
    with pytest.raises(ValueError):
        move_to_stage(job, "Hired")


def test_pipeline_follow_ups_and_response_rate():
    applied = move_to_stage(new_job(company="A", title="x"), "Applied", today=date(2026, 12, 1))
    interview = dict(new_job(company="B", title="y"), stage="Interview")
    rejected = dict(new_job(company="C", title="z"), stage="Rejected", follow_up_on="2026-12-01")
    saved = new_job(company="D", title="w")
    jobs = [applied, interview, rejected, saved]

    assert pipeline_counts(jobs) == {"Saved": 1, "Applied": 1, "Interview": 1, "Offer": 0, "Rejected": 1}
    assert [j["company"] for j in due_follow_ups(jobs, today=date(2026, 12, 10))] == ["A"]
    assert due_follow_ups(jobs, today=date(2026, 12, 5)) == []
    assert response_rate(jobs) == 33
    assert response_rate([saved]) is None


def test_csv_round_trip():
    job = new_job(company="Zoho, Chennai", title="Dev", notes='Said "call me"', excitement=4)
    restored = from_csv(to_csv([job]))
    assert restored[0]["company"] == "Zoho, Chennai"
    assert restored[0]["notes"] == 'Said "call me"'
    assert restored[0]["excitement"] == 4


def test_csv_import_validates_columns():
    with pytest.raises(ValueError):
        from_csv("name,age\nA,1\n")
    assert from_csv("Company,Title\nAcme,Dev\n,\n")[0]["company"] == "Acme"


def test_normalize_job_survives_bad_values():
    job = normalize_job({"company": None, "excitement": "high", "stage": None})
    assert job["stage"] in STAGES and job["excitement"] == 3 and job["id"]


# ---------------- career messages ----------------

def test_parse_linkedin_trims_headlines():
    data = career_messages_service.parse_linkedin(json.dumps({
        "headlines": ["x" * 300, "B"], "about": "About me", "featured_skills": ["Python"], "tips": ["t"],
    }))
    assert len(data["headlines"][0]) == 220
    assert data["about"] == "About me"


def test_parse_email_requires_body():
    with pytest.raises(AIServiceError):
        career_messages_service.parse_email('{"subject": "Hi"}')


def test_generate_email_validates_type_and_passes_details(monkeypatch):
    seen = {}

    def fake(prompt, system_instruction):
        seen["prompt"] = prompt
        return '{"subject": "Follow-up", "body": "Dear Hiring Team, ..."}'

    monkeypatch.setattr(career_messages_service, "generate_text", fake)

    with pytest.raises(ValueError):
        career_messages_service.generate_email(sample_profile(), "Love letter", {})

    email = career_messages_service.generate_email(sample_profile(), "Application follow-up", {"company": "Zoho", "tone": "Warm"})
    assert email["subject"] == "Follow-up"
    assert "Zoho" in seen["prompt"] and "Warm" in seen["prompt"]


def test_mailto_link_encodes_text():
    from modules.career_messages import mailto_link
    link = mailto_link("Hi & thanks", "Line 1\nLine 2")
    assert link.startswith("mailto:?subject=Hi%20%26%20thanks")
    assert "%0A" in link


# ---------------- keyword highlighter ----------------

def test_highlight_prefers_longer_keywords_and_escapes():
    html = highlight_html("Machine learning <script> and Python", ["Python"], ["machine learning", "learning"])
    assert "&lt;script&gt;" in html
    assert html.count("<mark") == 2
    assert 'rai-kw-missing' in html and "Machine learning</mark>" in html


def test_keyword_spans_respect_word_boundaries():
    assert keyword_spans("JavaScript only", ["Java"], []) == []
    assert keyword_spans("C++ and Java.", ["C++", "Java"], []) == [(0, 3, "found"), (8, 12, "found")]


# ---------------- pages ----------------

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


def test_interview_coach_shows_questions_and_feedback():
    questions = interview_service.parse_questions(QUESTIONS)
    feedback = interview_service.parse_feedback('{"scores": {"structure": 8}, "improved_answer": "Stronger answer here"}')
    app = _app("Interview Coach", interview_questions=questions, interview_selected=0, interview_feedback={0: feedback})
    body = " ".join(element.proto.body for element in app.get("html"))
    assert "Tell me about a project." in body and "Stronger answer here" in body


def test_job_tracker_board_and_targeting():
    job = new_job(company="Zoho", title="Python Intern", job_description="Python, Django, SQL")
    app = _app("Job Tracker", tracked_jobs=[job])
    assert any("Zoho" in element.proto.body for element in app.get("html"))

    app.button(key=f"target_{job['id']}").click().run()
    profile = app.session_state["user_profile"]
    assert profile["target_company"] == "Zoho" and profile["job_description"] == "Python, Django, SQL"
    assert not app.exception


def test_follow_up_button_opens_career_messages():
    job = move_to_stage(new_job(company="Zoho", title="Intern"), "Applied", today=date(2020, 1, 1))
    app = _app("Job Tracker", tracked_jobs=[job])
    app.button(key=f"fu_mail_{job['id']}").click().run()
    assert not app.exception
    assert app.session_state["nav_page"] == "Career Messages"
    assert app.session_state["msg_type"] == "Application follow-up"
    assert app.session_state["msg_company"] == "Zoho"


def test_career_messages_shows_saved_email():
    app = _app("Career Messages", career_email={"type": "Interview thank-you", "subject": "Thank you", "body": "Dear Ms. Rao"})
    assert app.text_input(key="msg_subject_edit").value == "Thank you"
