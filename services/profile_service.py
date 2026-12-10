"""
Career profile: data model, validation, scoring and conversion.

Plain Python with no Streamlit code, so every rule here is unit
tested and shared by all pages.

Profile shape (dict):
    contact fields, target fields, skills (comma separated text),
    and lists of entries for education, experience, projects,
    certifications, achievements and languages. Every list entry
    carries an "id" used only by the user interface.
"""

import json
import re
import uuid


PROFILE_VERSION = 2

EXPERIENCE_LEVELS = ["Student", "Fresher", "Intern", "0-2 Years", "2-5 Years", "5+ Years"]

EXPERIENCE_TYPES = ["Internship", "Full-time", "Part-time", "Freelance", "Volunteer"]

PROFICIENCY_LEVELS = ["Native", "Fluent", "Professional", "Intermediate", "Basic"]

# Fields of each repeatable section, in display order.
SECTION_FIELDS = {
    "education": ["degree", "field", "institution", "location", "start", "end", "grade", "coursework"],
    "experience": ["type", "title", "company", "location", "start", "end", "current", "highlights"],
    "projects": ["name", "role", "technologies", "link", "start", "end", "highlights"],
    "certifications": ["name", "issuer", "date", "link"],
    "achievements": ["title", "date", "details"],
    "languages": ["language", "proficiency"],
}

TEXT_FIELDS = [
    "full_name", "headline", "email", "phone", "location",
    "linkedin", "github", "portfolio",
    "target_role", "target_company", "experience_level", "job_description",
    "summary", "technical_skills", "tools", "soft_skills", "interests",
]

REQUIRED_FIELDS = {
    "full_name": "Full name",
    "email": "Email address",
    "target_role": "Target job role",
    "technical_skills": "Technical skills",
}


# ---------------------------------------------------------------
# Creation
# ---------------------------------------------------------------

def new_entry_id():
    return uuid.uuid4().hex[:8]


def new_entry(section):
    """Return an empty entry for a repeatable section."""

    if section not in SECTION_FIELDS:
        raise ValueError(f"Unknown profile section: {section}")

    entry = {field: "" for field in SECTION_FIELDS[section]}
    entry["id"] = new_entry_id()

    if section == "experience":
        entry["type"] = "Internship"
        entry["current"] = False

    if section == "languages":
        entry["proficiency"] = "Professional"

    return entry


def new_profile():
    """Return an empty profile with one blank education and project entry."""

    profile = {field: "" for field in TEXT_FIELDS}
    profile["experience_level"] = "Student"

    for section in SECTION_FIELDS:
        profile[section] = []

    profile["education"].append(new_entry("education"))
    profile["projects"].append(new_entry("projects"))

    return profile


# ---------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------

def has_value(value):

    if value is None or value is False:
        return False

    if isinstance(value, (list, tuple, dict, set)):
        return len(value) > 0

    return bool(str(value).strip())


def split_items(text):
    """Split comma or newline separated text into clean unique items."""

    items = re.split(r"[,\n;]+", str(text or ""))
    seen = []

    for item in items:
        cleaned = item.strip(" -•\t")
        if cleaned and cleaned.lower() not in [s.lower() for s in seen]:
            seen.append(cleaned)

    return seen


def split_lines(text):
    """Split multi-line text into non-empty lines without bullet symbols."""

    return [
        line.strip().lstrip("-•*").strip()
        for line in str(text or "").splitlines()
        if line.strip().lstrip("-•*").strip()
    ]


def filled_entries(profile, section):
    """Entries of a section that contain at least one real value."""

    entries = profile.get(section) or []

    if isinstance(entries, str):
        return [entries] if entries.strip() else []

    result = []

    for entry in entries:
        if isinstance(entry, dict):
            meaningful = {
                key: value for key, value in entry.items()
                if key not in {"id", "type", "proficiency", "current"}
            }
            if any(has_value(value) for value in meaningful.values()):
                result.append(entry)
        elif has_value(entry):
            result.append(entry)

    return result


def primary_education(profile):
    """Return the first filled education entry, or an empty dict."""

    entries = filled_entries(profile, "education")

    if entries and isinstance(entries[0], dict):
        return entries[0]

    # Backward compatibility with the version 1 flat profile.
    return {
        "degree": profile.get("degree", ""),
        "institution": profile.get("institution", ""),
        "end": profile.get("graduation_year", ""),
        "grade": profile.get("grade", ""),
    }


# ---------------------------------------------------------------
# Validation
# ---------------------------------------------------------------

_EMAIL = re.compile(r"^[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_URL = re.compile(r"^(https?://)?([A-Za-z0-9-]+\.)+[A-Za-z]{2,}(/\S*)?$")


def validate_email(value):
    return bool(_EMAIL.match(str(value or "").strip()))


def validate_phone(value):
    """Allow +, spaces, dashes, dots and brackets; require 7 to 15 digits."""

    text = str(value or "").strip()

    if not re.fullmatch(r"[+\d\s().-]+", text):
        return False

    return 7 <= len(re.sub(r"\D", "", text)) <= 15


def validate_url(value):
    return bool(_URL.match(str(value or "").strip()))


def validate_profile(profile):
    """
    Return a list of (label, message) problems.

    Empty optional fields are fine; only values that are present
    but malformed, and missing required fields, are reported.
    """

    profile = profile or {}
    problems = []

    for field, label in REQUIRED_FIELDS.items():
        if not has_value(profile.get(field)):
            problems.append((label, "is required."))

    if not filled_entries(profile, "education"):
        problems.append(("Education", "add at least one degree or school."))

    email = profile.get("email", "")
    if has_value(email) and not validate_email(email):
        problems.append(("Email address", "is not a valid email."))

    phone = profile.get("phone", "")
    if has_value(phone) and not validate_phone(phone):
        problems.append(("Phone number", "should contain 7 to 15 digits."))

    for field, label in [("linkedin", "LinkedIn"), ("github", "GitHub"), ("portfolio", "Portfolio")]:
        value = profile.get(field, "")
        if has_value(value) and not validate_url(value):
            problems.append((label, "is not a valid web address."))

    for section, label_field in [("projects", "name"), ("certifications", "link")]:
        for entry in filled_entries(profile, section):
            link = entry.get("link", "") if isinstance(entry, dict) else ""
            if has_value(link) and not validate_url(link):
                name = entry.get(label_field) or section.title()
                problems.append((f"{name} link", "is not a valid web address."))

    return problems


def profile_readiness(profile):
    """
    Whether AI tools can use this profile.

    Returns (ready: bool, problems: list of "Label message" strings).
    """

    problems = [f"{label} {message}" for label, message in validate_profile(profile)]

    return (len(problems) == 0, problems)


# ---------------------------------------------------------------
# Profile strength
# ---------------------------------------------------------------

def _check(condition, points, tip):
    return (bool(condition), points, tip)


def calculate_profile_strength(profile):
    """
    Score profile completeness out of 100, by category.

    Returns:
        {
          "score": int,
          "categories": [{"name", "earned", "possible"}],
          "tips": [{"text", "gain"}]   # highest gain first
          "missing": [tip text]        # same order, for simple displays
        }
    """

    profile = profile or {}

    education = filled_entries(profile, "education")
    experience = filled_entries(profile, "experience")
    projects = [p for p in filled_entries(profile, "projects") if isinstance(p, dict)]
    legacy_projects = has_value(profile.get("projects")) and isinstance(profile.get("projects"), str)

    detailed_projects = [p for p in projects if len(split_lines(p.get("highlights"))) >= 2]
    technical = split_items(profile.get("technical_skills"))
    first_education = primary_education(profile)

    categories = {
        "Contact": [
            _check(has_value(profile.get("full_name")), 5, "Add your full name"),
            _check(validate_email(profile.get("email")), 5, "Add a valid email address"),
            _check(validate_phone(profile.get("phone")), 4, "Add a phone number"),
            _check(has_value(profile.get("location")), 2, "Add your city and country"),
            _check(any(has_value(profile.get(k)) for k in ("linkedin", "github", "portfolio")), 4, "Add a LinkedIn, GitHub or portfolio link"),
        ],
        "Target job": [
            _check(has_value(profile.get("target_role")), 6, "Add your target job role"),
            _check(has_value(profile.get("job_description")), 6, "Paste a target job description"),
            _check(has_value(profile.get("target_company")), 3, "Add a target company"),
        ],
        "Education": [
            _check(education or has_value(profile.get("degree")), 10, "Add your degree and institution"),
            _check(has_value(first_education.get("end")), 3, "Add your graduation year"),
            _check(has_value(first_education.get("grade")), 2, "Add your CGPA or percentage"),
        ],
        "Experience & projects": [
            _check(projects or legacy_projects, 10, "Add at least one project"),
            _check(detailed_projects, 5, "Describe a project in 2 or more bullet points"),
            _check(experience or has_value(profile.get("experience")), 6, "Add an internship or work experience"),
            _check(len(projects) >= 2, 4, "Add a second project"),
        ],
        "Skills": [
            _check(len(technical) >= 3, 6, "List at least 3 technical skills"),
            _check(len(technical) >= 8, 4, "List 8 or more technical skills"),
            _check(has_value(profile.get("soft_skills")), 3, "Add soft skills"),
            _check(has_value(profile.get("tools")), 2, "Add tools and platforms you use"),
        ],
        "Extras": [
            _check(filled_entries(profile, "certifications") or (isinstance(profile.get("certifications"), str) and has_value(profile.get("certifications"))), 4, "Add a certification"),
            _check(filled_entries(profile, "achievements") or (isinstance(profile.get("achievements"), str) and has_value(profile.get("achievements"))), 3, "Add an achievement or award"),
            _check(filled_entries(profile, "languages"), 3, "Add the languages you speak"),
        ],
    }

    total_earned = 0
    total_possible = 0
    summary = []
    tips = []

    for name, checks in categories.items():
        earned = sum(points for passed, points, _ in checks if passed)
        possible = sum(points for _, points, _ in checks)

        total_earned += earned
        total_possible += possible

        summary.append({"name": name, "earned": earned, "possible": possible})

        tips.extend(
            {"text": tip, "gain": points}
            for passed, points, tip in checks
            if not passed
        )

    tips.sort(key=lambda item: item["gain"], reverse=True)

    return {
        "score": round(total_earned / total_possible * 100),
        "categories": summary,
        "tips": tips,
        "missing": [tip["text"] for tip in tips],
    }


# ---------------------------------------------------------------
# Conversion
# ---------------------------------------------------------------

def clean_profile_for_ai(profile):
    """
    Remove interface-only data and empty values before sending a
    profile to the AI. Smaller, cleaner input means fewer chances
    for the model to misread or invent information.
    """

    profile = profile or {}
    cleaned = {}

    for key, value in profile.items():

        if key in SECTION_FIELDS and isinstance(value, list):
            entries = []

            for entry in filled_entries(profile, key):
                if isinstance(entry, dict):
                    item = {
                        k: v for k, v in entry.items()
                        if k != "id" and has_value(v)
                    }
                    if key == "experience" and entry.get("current"):
                        item["end"] = "Present"
                        item.pop("current", None)
                    if "highlights" in item:
                        item["highlights"] = split_lines(item["highlights"])
                    entries.append(item)
                else:
                    entries.append(entry)

            if entries:
                cleaned[key] = entries

        elif has_value(value):
            cleaned[key] = value.strip() if isinstance(value, str) else value

    return cleaned


def profile_to_json(profile):
    """Serialise a profile for download."""

    return json.dumps(
        {"resumeai_profile_version": PROFILE_VERSION, "profile": profile},
        indent=2,
        ensure_ascii=False,
    )


def normalize_profile(data):
    """
    Coerce any dict into a valid version 2 profile.
    Unknown keys are dropped; missing keys are created; every
    list entry gets an id. Used for uploads and AI imports.
    """

    if not isinstance(data, dict):
        raise ValueError("The profile file is not in the expected format.")

    profile = new_profile()

    for section in SECTION_FIELDS:
        profile[section] = []

    for field in TEXT_FIELDS:
        value = data.get(field, "")

        if isinstance(value, list):
            value = ", ".join(str(item) for item in value if has_value(item))

        profile[field] = str(value or "").strip()

    if profile["experience_level"] not in EXPERIENCE_LEVELS:
        profile["experience_level"] = "Student"

    _migrate_version_one(data)

    for section, fields in SECTION_FIELDS.items():
        entries = data.get(section) or []

        if not isinstance(entries, list):
            continue

        for raw in entries:
            if not isinstance(raw, dict):
                continue

            entry = new_entry(section)

            for field in fields:
                value = raw.get(field, entry.get(field, ""))

                if field == "current":
                    entry[field] = bool(value) and str(value).lower() not in {"false", "no", "0"}
                elif field == "highlights" and isinstance(value, list):
                    entry[field] = "\n".join(str(line).strip() for line in value if has_value(line))
                else:
                    entry[field] = str(value or "").strip()

            if section == "experience" and entry["type"] not in EXPERIENCE_TYPES:
                entry["type"] = "Full-time"

            if section == "languages" and entry["proficiency"] not in PROFICIENCY_LEVELS:
                entry["proficiency"] = "Professional"

            profile[section].append(entry)

    return profile


def _migrate_version_one(data):
    """
    Convert the original flat profile (degree, institution and
    free-text projects) into version 2 lists, in place.
    """

    if not isinstance(data.get("education"), list) and has_value(data.get("degree")):
        data["education"] = [{
            "degree": data.get("degree", ""),
            "institution": data.get("institution", ""),
            "end": data.get("graduation_year", ""),
            "grade": data.get("grade", ""),
        }]

    for section, title_field, body_field, title in (
        ("projects", "name", "highlights", "Projects"),
        ("experience", "title", "highlights", "Experience"),
        ("certifications", "name", None, None),
        ("achievements", "title", None, None),
    ):
        value = data.get(section)

        if isinstance(value, str) and value.strip():
            if body_field:
                data[section] = [{title_field: title, body_field: value}]
            else:
                data[section] = [{title_field: line} for line in split_lines(value)]


def profile_from_json(text):
    """Load a profile from downloaded JSON text."""

    try:
        data = json.loads(text)
    except (TypeError, ValueError) as error:
        raise ValueError("This file is not a valid ResumeAI profile.") from error

    if isinstance(data, dict) and "profile" in data:
        data = data["profile"]

    return normalize_profile(data)


def sample_profile():
    """A fictional, complete profile for demonstrations and testing."""

    return normalize_profile({
        "full_name": "Aarav Sharma",
        "headline": "Aspiring Python Developer",
        "email": "aarav.sharma@example.com",
        "phone": "+91 98765 43210",
        "location": "Chennai, India",
        "linkedin": "https://linkedin.com/in/aarav-sharma-example",
        "github": "https://github.com/aarav-example",
        "target_role": "Junior Python Developer",
        "target_company": "Example Technologies",
        "experience_level": "Student",
        "job_description": (
            "We are hiring a Junior Python Developer to build and maintain "
            "web applications. Required: Python, SQL, REST APIs, Git and "
            "problem solving. Nice to have: Docker, cloud basics and "
            "experience with Streamlit or Flask."
        ),
        "technical_skills": "Python, Java, SQL, HTML, CSS, JavaScript, Streamlit, Flask, REST APIs",
        "tools": "Git, GitHub, VS Code, MySQL, Postman",
        "soft_skills": "Communication, Teamwork, Problem Solving, Time Management",
        "education": [{
            "degree": "B.Tech", "field": "Information Technology",
            "institution": "ABC College of Engineering", "location": "Chennai",
            "start": "2024", "end": "2028", "grade": "8.4 CGPA",
            "coursework": "Data Structures, Database Management Systems, Web Technologies",
        }],
        "experience": [{
            "type": "Internship", "title": "Python Developer Intern",
            "company": "Example Software Pvt Ltd", "location": "Remote",
            "start": "May 2026", "end": "Jun 2026", "current": False,
            "highlights": (
                "Built REST API endpoints in Flask for an internal reporting tool\n"
                "Wrote SQL queries to generate weekly summary reports\n"
                "Fixed bugs reported by the QA team and documented the fixes"
            ),
        }],
        "projects": [
            {
                "name": "Smart Expense Tracker", "role": "Developer",
                "technologies": "Python, Streamlit, SQLite",
                "link": "https://github.com/aarav-example/expense-tracker",
                "highlights": (
                    "Built a web app to record and categorise daily expenses\n"
                    "Added monthly charts that summarise spending by category\n"
                    "Stored data in SQLite with input validation on every form"
                ),
            },
            {
                "name": "Library Management System", "role": "Team member",
                "technologies": "Java, MySQL",
                "highlights": (
                    "Designed the database schema for books, members and loans\n"
                    "Implemented book search and overdue-fine calculation"
                ),
            },
        ],
        "certifications": [
            {"name": "Python for Everybody", "issuer": "Coursera", "date": "2025"},
        ],
        "achievements": [
            {"title": "Finalist, college hackathon", "date": "2025", "details": "Team of 4 among the top 10 teams"},
        ],
        "languages": [
            {"language": "English", "proficiency": "Fluent"},
            {"language": "Tamil", "proficiency": "Native"},
        ],
    })


# ---------------------------------------------------------------
# Workspace status
# ---------------------------------------------------------------

def get_workspace_status(session_state):
    """Summarise progress across the main workflow steps."""

    profile = session_state.get("user_profile") or {}

    skill_analysis = session_state.get("skill_analysis") or {}
    ats_analysis = session_state.get("ats_analysis") or {}

    ready, _ = profile_readiness(profile)

    return {
        "profile_saved": ready,
        "profile_strength": calculate_profile_strength(profile)["score"] if profile else 0,
        "resume_ready": bool(str(session_state.get("generated_resume") or "").strip()),
        "cover_letter_ready": bool(str(session_state.get("generated_cover_letter") or "").strip()),
        "skill_match": skill_analysis.get("match_percentage"),
        "ats_coverage": ats_analysis.get("overall_score", ats_analysis.get("match_percentage")),
    }
