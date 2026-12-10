"""
Apply-Ready Check and Application Kit (no AI).

Inspired by Zety's "Resume Check" and the "Download & Send" step of
Zety and Resume Now: before applying, the documents are checked
against a short professional checklist, then everything the
candidate needs is packed into one ZIP file named for the job.
"""

import io
import re
import zipfile
from datetime import date

from services.bullet_checker import analyze_resume
from services.content_library import placeholders
from services.docx_export import build_cover_letter_docx, build_resume_docx, build_resume_text
from services.export_utils import safe_filename
from services.job_match import match_job
from services.pdf_export import build_cover_letter_pdf, build_resume_pdf, page_count
from services.portfolio_export import build_portfolio_html
from services.profile_service import profile_readiness
from services.resume_document import build_resume_document


PASS, WARN, FAIL = "pass", "warn", "fail"
POINTS = {PASS: 1.0, WARN: 0.5, FAIL: 0.0}


def _check(check_id, label, status, detail, fix_page=None):
    return {"id": check_id, "label": label, "status": status, "detail": detail, "fix_page": fix_page}


def readiness_checks(profile, resume="", letter="", job_description="", pages=None):
    """
    Pre-submit checklist. Returns a list of checks, each with a status
    (pass / warn / fail), a short explanation and the page that fixes it.
    `pages` is the resume's PDF page count when known.
    """

    profile = profile or {}
    resume = resume or ""
    letter = letter or ""
    company = (profile.get("target_company") or "").strip()
    checks = []

    ready, problems = profile_readiness(profile)
    checks.append(_check(
        "profile", "Career profile complete",
        PASS if ready else FAIL,
        "All required details are filled in." if ready else "Still needed: " + "; ".join(problems[:3]) + ".",
        "Personal Information",
    ))

    if not resume.strip():
        checks.append(_check("resume", "Resume generated", FAIL, "Generate your resume first.", "Resume Builder"))
    else:
        checks.append(_check("resume", "Resume generated", PASS, f"{len(resume.split())} words.", "Resume Builder"))

        lowered = resume.lower()
        email = (profile.get("email") or "").lower()
        has_email = bool(email and email in lowered) or bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", resume))
        has_phone = bool(re.search(r"\+?\d[\d\s-]{8,}\d", resume))
        has_link = bool(re.search(r"linkedin\.com|github\.com|https?://", lowered))
        missing = [name for name, ok in (("email", has_email), ("phone", has_phone), ("LinkedIn or GitHub link", has_link)) if not ok]
        checks.append(_check(
            "contact", "Contact details on the resume",
            PASS if not missing else (FAIL if not has_email else WARN),
            "Email, phone and a profile link are all there." if not missing else "Missing: " + ", ".join(missing) + ".",
            "Personal Information",
        ))

        if pages is not None:
            checks.append(_check(
                "length", "Resume length",
                PASS if pages <= 2 else WARN,
                f"{pages} page{'s' if pages != 1 else ''}. "
                + ("Recruiters prefer 1 page for freshers and at most 2 pages." if pages <= 2 else "Shorten it to 1–2 pages."),
                "Resume Builder",
            ))

        content = analyze_resume(resume)
        score = content["overall"]
        checks.append(_check(
            "bullets", "Bullet points are strong",
            PASS if score >= 70 else WARN if score >= 50 else FAIL,
            f"Content score {score}/100: {content['strong_verb_share']}% start with action verbs, "
            f"{content['metric_share']}% show a result.",
            "Resume Checker",
        ))

    unfilled = placeholders(resume) + placeholders(letter)
    if resume.strip() or letter.strip():
        checks.append(_check(
            "placeholders", "No unfilled [placeholders]",
            FAIL if unfilled else PASS,
            f"Replace or delete: {', '.join(dict.fromkeys(unfilled))[:160]}." if unfilled else "No template text left behind.",
            "Resume Builder",
        ))

    if job_description.strip():
        report = match_job(job_description, profile, resume)
        score = report["score"]
        missing = report["missing_required"][:4]
        checks.append(_check(
            "match", "Skills match the job",
            PASS if score >= 70 else WARN if score >= 40 else FAIL,
            f"Estimated match {score}%." + (f" Required but missing: {', '.join(missing)}." if missing else ""),
            "Job Match",
        ))
    else:
        checks.append(_check(
            "match", "Skills match the job", WARN,
            "Add the job description to check how well you match.", "Personal Information",
        ))

    if not letter.strip():
        checks.append(_check("letter", "Cover letter ready", WARN, "Optional, but a tailored letter improves your chances.", "Cover Letter"))
    else:
        words = len(letter.split())
        mentions = bool(company and company.lower() in letter.lower())
        status = PASS if (150 <= words <= 450 and (mentions or not company)) else WARN
        detail = f"{words} words" + (f", mentions {company}." if mentions else (f", but does not mention {company}." if company else "."))
        checks.append(_check("letter", "Cover letter ready", status, detail, "Cover Letter"))

    return checks


def readiness_score(checks):
    if not checks:
        return 0
    return round(sum(POINTS[c["status"]] for c in checks) / len(checks) * 100)


def checklist_text(checks, profile, job_description=""):
    """Plain-text checklist included in the kit."""

    icons = {PASS: "[x]", WARN: "[!]", FAIL: "[ ]"}
    role = profile.get("target_role") or "the role"
    company = profile.get("target_company") or "the company"

    lines = [
        f"APPLICATION KIT – {profile.get('full_name', '')}",
        f"Role: {role} at {company}",
        f"Prepared: {date.today():%d %b %Y}",
        f"Readiness: {readiness_score(checks)}%",
        "",
        "CHECKLIST",
    ]
    lines += [f"{icons[c['status']]} {c['label']}: {c['detail']}" for c in checks]
    lines += [
        "",
        "BEFORE YOU SEND",
        "[ ] Read the resume and cover letter once more, aloud.",
        "[ ] Upload the PDF resume unless the job portal asks for Word.",
        "[ ] Paste Resume.txt into plain-text fields on job portals.",
        "[ ] Save the job in the ResumeAI Job Tracker and set a follow-up date.",
        "",
        "Scores are estimates from ResumeAI, not official ATS results.",
    ]

    if job_description.strip():
        lines += ["", "JOB DESCRIPTION", job_description.strip()]

    return "\n".join(lines) + "\n"


def build_application_zip(profile, resume, letter="", template="Professional", accent=None, job_description="", checks=None):
    """
    ZIP with everything for one application. Returns (zip_bytes, file_names).
    """

    profile = profile or {}
    name = profile.get("full_name", "")
    company = profile.get("target_company", "")
    files = {}

    if resume.strip():
        document = build_resume_document(resume)
        files[safe_filename(name, "Resume", extension="pdf")] = build_resume_pdf(document, template, accent=accent)
        files[safe_filename(name, "Resume", extension="docx")] = build_resume_docx(document, template, accent=accent)
        files[safe_filename(name, "Resume", extension="txt")] = build_resume_text(document).encode("utf-8")

    if letter.strip():
        files[safe_filename(name, "Cover_Letter", company, extension="pdf")] = build_cover_letter_pdf(letter, template, name, accent)
        files[safe_filename(name, "Cover_Letter", company, extension="docx")] = build_cover_letter_docx(letter, template, name, accent)

    if name.strip():
        files["Portfolio_Website/index.html"] = build_portfolio_html(profile, accent).encode("utf-8")

    checks = checks if checks is not None else readiness_checks(profile, resume, letter, job_description)
    files["Application_Checklist.txt"] = checklist_text(checks, profile, job_description).encode("utf-8")

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_name, data in files.items():
            archive.writestr(file_name, data)

    return buffer.getvalue(), list(files)


def kit_filename(profile):
    return safe_filename(profile.get("full_name", ""), profile.get("target_company", "") or "Application", "Kit", extension="zip")


def resume_pages(resume, template="Professional", accent=None):
    """PDF page count of the resume in the chosen template (None if empty)."""

    if not (resume or "").strip():
        return None

    return page_count(build_resume_pdf(build_resume_document(resume), template, accent=accent))
