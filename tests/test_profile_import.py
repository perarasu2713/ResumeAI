"""Offline tests for importing an existing resume into a profile."""

import pytest

from services import profile_import_service as importer
from services.ai_errors import AIServiceError


def test_ai_json_is_normalised_into_a_profile():

    response = """```json
    {"full_name": "Jane Doe", "email": "jane@example.com",
     "technical_skills": "Python, SQL",
     "education": [{"degree": "B.Tech", "institution": "ABC"}],
     "projects": [{"name": "Tracker", "highlights": ["Built it", "Shipped it"]}]}
    ```"""

    profile = importer.parse_import_response(response)

    assert profile["full_name"] == "Jane Doe"
    assert profile["projects"][0]["highlights"] == "Built it\nShipped it"
    assert profile["projects"][0]["id"]


def test_slightly_broken_json_is_repaired():

    profile = importer.parse_import_response('{"full_name": "Jane", "email": "j@x.com",}')

    assert profile["full_name"] == "Jane"


def test_non_object_response_is_rejected():

    with pytest.raises(AIServiceError):
        importer.parse_import_response('["not", "an", "object"]')


def test_import_uses_extracted_text(monkeypatch):

    monkeypatch.setattr(importer, "extract_resume_text", lambda file: "Jane Doe resume text")

    captured = {}

    def fake_generate(prompt, system_instruction):
        captured["prompt"] = prompt
        return '{"full_name": "Jane Doe"}'

    monkeypatch.setattr(importer, "generate_text", fake_generate)

    profile = importer.import_profile_from_resume(object())

    assert "Jane Doe resume text" in captured["prompt"]
    assert profile["full_name"] == "Jane Doe"
