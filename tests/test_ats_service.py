"""Offline tests for the ATS & HR panel service and report."""

import io
import json

import pytest
from pypdf import PdfReader

from services import ats_service
from services.report_export import build_ats_report_pdf
from services.resume_document import build_resume_document
from services.docx_export import build_resume_text
from tests.fixtures_resume import SAMPLE_RESUME

PANEL_RESPONSE = {
    "required_keywords": ["Python", "SQL", "Kubernetes", "REST APIs", "Python"],
    "panel": {
        "ats_parser": {"score": 92, "verdict": "Reads cleanly.", "findings": ["Standard headings"]},
        "recruiter": {"score": "78", "shortlist": "yes", "first_impression": "Clear projects.", "strengths": ["Flask"], "concerns": ["No metrics"]},
        "hiring_manager": {"score": 140, "technical_fit": "Good junior fit.", "strengths": [], "gaps": ["Docker"], "interview_questions": ["How did you validate input?"]},
    },
    "section_feedback": [{"section": "Projects", "rating": "Excellent!!", "feedback": "Add outcomes."}, {"section": "X", "feedback": ""}],
    "bullet_rewrites": [{"original": "Made app", "improved": "Built an app", "reason": "Verb"}] * 5,
    "red_flags": [],
    "strengths": ["Python"],
    "recommendations": ["Add Docker if true"],
    "formatting_feedback": ["Good"],
    "summary": "Solid fresher resume.",
}


def test_panel_response_is_normalised():

    result = ats_service._parse_ai_response("```json\n" + json.dumps(PANEL_RESPONSE) + "\n```")

    assert result["panel"]["recruiter"]["score"] == 78
    assert result["panel"]["recruiter"]["shortlist"] == "Yes"
    assert result["panel"]["hiring_manager"]["score"] == 100
    assert result["section_feedback"] == [{"section": "Projects", "rating": "Good", "feedback": "Add outcomes."}]
    assert len(result["bullet_rewrites"]) == 3


def test_missing_panel_does_not_crash():

    result = ats_service._parse_ai_response('{"required_keywords": ["Python"]}')

    assert result["panel"]["ats_parser"]["score"] is None
    assert result["panel"]["recruiter"]["shortlist"] == "Maybe"


def test_no_keywords_is_a_clear_error():

    with pytest.raises(ValueError, match="more detailed job description"):
        ats_service._parse_ai_response('{"required_keywords": []}')


def test_keyword_coverage_uses_real_resume_text():

    coverage = ats_service._calculate_keyword_coverage(["Python", "Docker", "C++", "python"], "Built tools in Python and C++.")

    assert coverage["matched_keywords"] == ["Python", "C++", "python"] or coverage["matched_keywords"][:2] == ["Python", "C++"]
    assert "Docker" in coverage["missing_keywords"]


def _analysis(monkeypatch):

    monkeypatch.setattr(ats_service, "generate_text", lambda prompt, system_instruction: json.dumps(PANEL_RESPONSE))

    text = build_resume_text(build_resume_document(SAMPLE_RESUME))

    return ats_service.analyze_resume(text, "Junior Python developer with SQL, Docker, REST APIs", pages=1)


def test_full_analysis_combines_all_sources(monkeypatch):

    analysis = _analysis(monkeypatch)

    assert set(analysis["category_scores"]) == {"Keywords", "ATS readability", "Content", "Impact"}
    assert 0 <= analysis["overall_score"] <= 100
    assert "Kubernetes" in analysis["missing_keywords"]
    assert "Python" in analysis["matched_keywords"]
    assert analysis["pages"] == 1
    assert analysis["word_count"] > 50
    assert analysis["checks"]


def test_empty_inputs_are_rejected():

    with pytest.raises(ValueError):
        ats_service.analyze_resume("", "job")
    with pytest.raises(ValueError):
        ats_service.analyze_resume("resume", "  ")


def test_ats_report_pdf_contains_every_part(monkeypatch):

    pdf = build_ats_report_pdf(_analysis(monkeypatch), "Aarav Sharma", "ResumeAI resume")
    text = " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)

    for phrase in ["Resume Review", "Solid fresher resume", "Recruiter", "Shortlist: Yes", "How did you validate input?", "Missing keywords", "Built an app", "not official scores"]:
        assert phrase in text, phrase


def test_extract_resume_reports_pdf_pages():

    from services.pdf_export import build_resume_pdf
    from services.resume_parser import extract_resume

    class Upload:
        name = "resume.pdf"
        def __init__(self, data): self._data = data
        def getvalue(self): return self._data

    pdf = build_resume_pdf(build_resume_document(SAMPLE_RESUME), "Professional")
    result = extract_resume(Upload(pdf))

    assert result["pages"] == 1
    assert result["file_type"] == "pdf"
    assert "Aarav Sharma" in result["text"]
