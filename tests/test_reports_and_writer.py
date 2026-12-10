"""Offline tests for the skill report, AI writer and prompt options."""

import io

import pytest
from pypdf import PdfReader

from prompts.ats_prompts import build_ats_prompt
from prompts.common import today_text
from prompts.cover_letter_prompts import build_cover_letter_prompt
from prompts.skill_suggestions_prompts import build_skill_prompt
from prompts.writer_prompts import WRITER_SYSTEM_INSTRUCTION, build_writer_prompt
from services import writer_service
from services.ai_errors import AIServiceError
from services.profile_service import sample_profile
from services.report_export import build_skill_report_pdf, sort_roadmap

ANALYSIS = {
    "target_role": "Junior Python Developer",
    "match_percentage": 67,
    "matched_skills": ["Python", "SQL", "Git"],
    "missing_skills": ["Docker", "Cloud basics"],
    "recommended_skills": ["PyTest"],
    "analysis_summary": "Strong Python base; container skills missing.",
    "learning_roadmap": [
        {"skill": "PyTest", "type": "Technical", "priority": "Low", "estimated_time": "1 week", "reason": "Testing", "learning_action": "Write tests"},
        {"skill": "Docker", "type": "Technical", "priority": "High", "estimated_time": "2 weeks", "reason": "Required", "learning_action": "Containerise a Flask app"},
        {"skill": "Presentation", "type": "Soft", "priority": "Medium", "estimated_time": "Ongoing", "reason": "Client demos", "learning_action": "Present a project"},
    ],
}


# ---------- date fix ----------

def test_ats_and_skill_prompts_include_todays_date():

    assert today_text() in build_ats_prompt("resume text", "job text")
    assert today_text() in build_skill_prompt(sample_profile(), "job text")


def test_ats_prompt_explains_icon_artifacts():

    from prompts.ats_prompts import ATS_SYSTEM_INSTRUCTION

    assert "icons or graphics" in ATS_SYSTEM_INSTRUCTION


# ---------- skill report ----------

def test_roadmap_is_sorted_by_priority():

    assert [i["skill"] for i in sort_roadmap(ANALYSIS["learning_roadmap"])] == ["Docker", "Presentation", "PyTest"]


def test_skill_report_pdf_contains_the_analysis():

    pdf = build_skill_report_pdf(ANALYSIS, "Aarav Sharma", "Junior Python Developer")
    text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)

    for phrase in ["Skill Gap Analysis", "67%", "Docker", "Containerise a Flask app", "Presentation", "indicative estimate"]:
        assert phrase in text


def test_skill_report_handles_missing_optional_fields():

    pdf = build_skill_report_pdf({"matched_skills": [], "missing_skills": []})

    assert pdf.startswith(b"%PDF")


# ---------- cover letter options ----------

def test_cover_letter_prompt_includes_tone_length_and_highlights():

    prompt = build_cover_letter_prompt(
        sample_profile(), "Example Tech", "Developer", "Build APIs",
        tone="Formal", length="Short", highlights=["Project: Smart Expense Tracker"],
    )

    assert "traditional and respectful" in prompt
    assert "180-220 words" in prompt
    assert "Project: Smart Expense Tracker" in prompt


def test_cover_letter_prompt_defaults_are_safe():

    prompt = build_cover_letter_prompt(sample_profile(), "Example Tech", "Developer", "Build APIs", tone="Unknown", length="Huge")

    assert "confident, polished" in prompt
    assert "250-320 words" in prompt


# ---------- AI writer ----------

def test_writer_prompt_forbids_new_facts():

    assert "Do not add tools, numbers" in WRITER_SYSTEM_INSTRUCTION

    prompt = build_writer_prompt({"id": "x", "name": "Tracker", "highlights": "made an app"}, "projects", "Developer")

    assert "made an app" in prompt
    assert '"id"' not in prompt


def test_writer_needs_existing_points():

    with pytest.raises(ValueError, match="Write a few points"):
        build_writer_prompt({"name": "Tracker", "highlights": ""}, "projects")


def test_writer_parses_and_limits_bullets():

    bullets = writer_service.parse_bullets('```json\n{"bullets": ["- Built X", "• Added Y", "", "A", "B", "C", "D"]}\n```')

    assert bullets[:2] == ["Built X", "Added Y"]
    assert len(bullets) == 5


def test_writer_rejects_empty_suggestions():

    with pytest.raises(AIServiceError):
        writer_service.parse_bullets('{"bullets": []}')


def test_improve_highlights_uses_gemini(monkeypatch):

    monkeypatch.setattr(writer_service, "generate_text", lambda prompt, system_instruction: '{"bullets": ["Built a tracker app"]}')

    assert writer_service.improve_highlights({"name": "T", "highlights": "made app"}, "projects") == ["Built a tracker app"]
