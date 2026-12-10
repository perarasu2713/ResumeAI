"""Offline tests for the career profile model, validation and scoring."""

import json

import pytest

from services import profile_service as ps


def _ready_profile():
    profile = ps.new_profile()
    profile.update({
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "target_role": "Developer",
        "technical_skills": "Python, SQL",
    })
    profile["education"][0].update({"degree": "B.Tech", "institution": "ABC College"})
    return profile


# ---------- creation ----------

def test_new_profile_has_every_section():

    profile = ps.new_profile()

    for section in ps.SECTION_FIELDS:
        assert isinstance(profile[section], list)

    assert len(profile["education"]) == 1
    assert profile["education"][0]["id"]


def test_new_entry_ids_are_unique():

    ids = {ps.new_entry("projects")["id"] for _ in range(50)}

    assert len(ids) == 50


def test_unknown_section_is_rejected():

    with pytest.raises(ValueError):
        ps.new_entry("hobbies")


# ---------- validation ----------

@pytest.mark.parametrize("email, valid", [
    ("jane@example.com", True),
    ("jane.o'neil+jobs@mail.co.in", True),
    ("jane@", False),
    ("jane example.com", False),
    ("", False),
])
def test_email_validation(email, valid):
    assert ps.validate_email(email) is valid


@pytest.mark.parametrize("phone, valid", [
    ("+91 98765 43210", True),
    ("(044) 2345-6789", True),
    ("12345", False),
    ("call me maybe", False),
    ("+1234567890123456", False),
])
def test_phone_validation(phone, valid):
    assert ps.validate_phone(phone) is valid


@pytest.mark.parametrize("url, valid", [
    ("https://github.com/jane", True),
    ("linkedin.com/in/jane-doe", True),
    ("jane.dev", True),
    ("not a link", False),
    ("http://", False),
])
def test_url_validation(url, valid):
    assert ps.validate_url(url) is valid


def test_empty_profile_is_not_ready_and_lists_required_fields():

    ready, problems = ps.profile_readiness(ps.new_profile())

    assert ready is False
    assert any("Full name" in p for p in problems)
    assert any("Education" in p for p in problems)


def test_complete_required_fields_make_profile_ready():

    ready, problems = ps.profile_readiness(_ready_profile())

    assert ready is True
    assert problems == []


def test_malformed_optional_fields_block_readiness():

    profile = _ready_profile()
    profile["phone"] = "abc"
    profile["github"] = "not a link"

    ready, problems = ps.profile_readiness(profile)

    assert ready is False
    assert any("Phone" in p for p in problems)
    assert any("GitHub" in p for p in problems)


# ---------- strength ----------

def test_empty_profile_scores_zero_with_tips():

    result = ps.calculate_profile_strength(ps.new_profile())

    assert result["score"] == 0
    assert result["tips"][0]["gain"] >= result["tips"][-1]["gain"]
    assert sum(c["possible"] for c in result["categories"]) == 100


def test_sample_profile_scores_one_hundred():

    result = ps.calculate_profile_strength(ps.sample_profile())

    assert result["score"] == 100
    assert result["tips"] == []


def test_strength_increases_when_a_project_is_described():

    profile = _ready_profile()
    before = ps.calculate_profile_strength(profile)["score"]

    profile["projects"][0].update({"name": "App", "highlights": "Built X\nAdded Y"})
    after = ps.calculate_profile_strength(profile)["score"]

    assert after - before == 15


# ---------- conversion ----------

def test_clean_profile_for_ai_removes_ids_and_empty_values():

    profile = ps.sample_profile()
    profile["projects"].append(ps.new_entry("projects"))

    cleaned = ps.clean_profile_for_ai(profile)
    text = json.dumps(cleaned)

    assert '"id"' not in text
    assert len(cleaned["projects"]) == 2
    assert isinstance(cleaned["projects"][0]["highlights"], list)
    assert "interests" not in cleaned


def test_current_job_is_sent_as_present():

    profile = _ready_profile()
    profile["experience"] = [{**ps.new_entry("experience"), "title": "Intern", "current": True}]

    assert ps.clean_profile_for_ai(profile)["experience"][0]["end"] == "Present"


def test_json_round_trip_preserves_profile():

    original = ps.sample_profile()
    restored = ps.profile_from_json(ps.profile_to_json(original))

    assert restored["full_name"] == original["full_name"]
    assert restored["projects"][0]["name"] == original["projects"][0]["name"]
    assert len(restored["languages"]) == 2


def test_invalid_json_is_rejected_with_clear_message():

    with pytest.raises(ValueError, match="not a valid ResumeAI profile"):
        ps.profile_from_json("{broken")


def test_normalize_handles_lists_unknown_values_and_missing_ids():

    profile = ps.normalize_profile({
        "full_name": "Jane",
        "technical_skills": ["Python", "SQL"],
        "experience": [{"title": "Dev", "type": "Pirate", "highlights": ["A", "B"]}],
        "languages": [{"language": "English", "proficiency": "Legendary"}],
        "unknown_field": "ignored",
    })

    assert profile["technical_skills"] == "Python, SQL"
    assert profile["experience"][0]["type"] == "Full-time"
    assert profile["experience"][0]["highlights"] == "A\nB"
    assert profile["experience"][0]["id"]
    assert profile["languages"][0]["proficiency"] == "Professional"
    assert "unknown_field" not in profile


def test_version_one_profile_is_migrated():

    old = {
        "full_name": "Jane", "email": "jane@example.com", "target_role": "Dev",
        "degree": "B.Tech", "institution": "ABC", "graduation_year": "2028",
        "technical_skills": "Python", "projects": "Project 1: Tracker",
        "certifications": "Course A\nCourse B",
    }

    profile = ps.normalize_profile(old)

    assert profile["education"][0]["degree"] == "B.Tech"
    assert profile["education"][0]["end"] == "2028"
    assert profile["projects"][0]["highlights"] == "Project 1: Tracker"
    assert len(profile["certifications"]) == 2
    assert ps.profile_readiness(profile)[0] is True


def test_split_items_removes_duplicates_and_blanks():

    assert ps.split_items("Python, python,  SQL\n\nGit;") == ["Python", "SQL", "Git"]


def test_workspace_status_uses_readiness():

    state = {
        "user_profile": _ready_profile(),
        "generated_resume": "# Jane",
        "generated_cover_letter": "",
        "ats_analysis": {"match_percentage": 62.5},
    }

    status = ps.get_workspace_status(state)

    assert status["profile_saved"] is True
    assert status["resume_ready"] is True
    assert status["cover_letter_ready"] is False
    assert status["ats_coverage"] == 62.5
    assert status["skill_match"] is None

    state["user_profile"] = ps.new_profile()
    assert ps.get_workspace_status(state)["profile_saved"] is False
