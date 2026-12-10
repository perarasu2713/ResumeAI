"""
Rule-based resume checks (no AI).

Deterministic checks that recruiters and ATS software care about.
The same resume always gets the same result, which makes these
checks reliable, explainable and testable, unlike AI opinions.

Each check returns:
    {"id", "category", "label", "status": "pass"|"warn"|"fail", "detail", "fix"}
"""

import re


CATEGORIES = ["ATS readability", "Content", "Impact"]

ACTION_VERBS = {
    "accelerated", "achieved", "added", "administered", "analysed", "analyzed", "architected",
    "automated", "boosted", "built", "collaborated", "completed", "configured", "conducted",
    "containerised", "containerized", "coordinated", "created", "cut", "debugged", "decreased",
    "defined", "delivered", "deployed", "designed", "developed", "devised", "documented",
    "drove", "eliminated", "enabled", "engineered", "enhanced", "established", "evaluated",
    "executed", "expanded", "facilitated", "fixed", "formulated", "generated", "guided",
    "handled", "identified", "implemented", "improved", "increased", "initiated", "integrated",
    "introduced", "investigated", "launched", "led", "maintained", "managed", "mentored",
    "migrated", "modelled", "modeled", "monitored", "optimised", "optimized", "orchestrated",
    "organised", "organized", "overcame", "owned", "performed", "pioneered", "planned",
    "presented", "processed", "produced", "programmed", "prototyped", "published", "queried",
    "rebuilt", "redesigned", "reduced", "refactored", "resolved", "restructured", "reviewed",
    "scaled", "scripted", "secured", "shipped", "simplified", "solved", "spearheaded",
    "standardised", "standardized", "streamlined", "strengthened", "structured", "supported",
    "tested", "trained", "transformed", "translated", "tuned", "upgraded", "utilised",
    "utilized", "validated", "visualised", "visualized", "won", "wrote", "established",
    "earned", "ranked", "secured", "authored", "contributed", "participated", "volunteered",
}

WEAK_PHRASES = [
    "responsible for", "worked on", "helped with", "duties included", "tasks included",
    "various", "etc.", "involved in", "hard worker", "team player", "go-getter",
    "detail-oriented", "references available",
]

SECTION_PATTERNS = {
    "experience": r"(work\s+)?experience|employment|internships?|work history",
    "education": r"education|academic background|academic qualifications?|qualifications?",
    "skills": r"skills|technical skills|technologies|competencies",
    "projects": r"projects?",
    "summary": r"summary|profile|objective|about me",
}

_BULLET = re.compile(r"^\s*([-•●▪*◦‣]|\d+[.)])\s+")
_EMAIL = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
_LINK = re.compile(r"(linkedin\.com/|github\.com/|https?://|www\.)", re.IGNORECASE)
_NUMBER = re.compile(r"\d")
_PRIVATE_USE = re.compile("[-]")
_ARTIFACT = re.compile(r"(?:^|\s)/[a-z]{2,4}(?=\s|$)")


def _check(id_, category, label, status, detail, fix=""):
    return {
        "id": id_, "category": category, "label": label,
        "status": status, "detail": detail, "fix": fix,
    }


def _lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def bullet_lines(text):
    """Lines that look like resume bullets (bullet symbol, or a long sentence line)."""

    bullets = []

    for line in _lines(text):
        if _BULLET.match(line):
            bullets.append(_BULLET.sub("", line).strip())

    return bullets


def _first_word(line):
    match = re.match(r"[A-Za-z]+", line.strip())
    return match.group(0).lower() if match else ""


def find_sections(text):
    """Which standard sections appear as headings (short lines)."""

    found = set()

    for line in _lines(text):
        cleaned = re.sub(r"[^A-Za-z &/]", "", line).strip().lower()

        if not cleaned or len(cleaned) > 40:
            continue

        # A heading is a short line containing a section word,
        # e.g. "PROFESSIONAL SUMMARY" or "Academic Projects".
        if len(cleaned.split()) > 5:
            continue

        for name, pattern in SECTION_PATTERNS.items():
            if re.search(rf"\b({pattern})\b", cleaned):
                found.add(name)

    return found


def run_checks(resume_text, pages=None):
    """Run every rule-based check on extracted resume text."""

    text = resume_text or ""
    lower = text.lower()
    words = re.findall(r"[A-Za-z][A-Za-z+#.\-]*", text)
    word_count = len(words)
    bullets = bullet_lines(text)
    sections = find_sections(text)

    checks = []

    # ---------------- ATS readability ----------------

    checks.append(_check(
        "email", "ATS readability", "Email address",
        "pass" if _EMAIL.search(text) else "fail",
        "An email address was found." if _EMAIL.search(text) else "No email address was found.",
        "Add a professional email address in the header.",
    ))

    phone_found = any(7 <= len(re.sub(r"\D", "", m)) <= 15 for m in _PHONE.findall(text))
    checks.append(_check(
        "phone", "ATS readability", "Phone number",
        "pass" if phone_found else "warn",
        "A phone number was found." if phone_found else "No phone number was found.",
        "Add a phone number with your country code, e.g. +91 98765 43210.",
    ))

    checks.append(_check(
        "links", "ATS readability", "Profile links",
        "pass" if _LINK.search(text) else "warn",
        "A LinkedIn, GitHub or website link was found." if _LINK.search(text) else "No LinkedIn, GitHub or portfolio link was found.",
        "Add your LinkedIn and GitHub URLs so recruiters can verify your work.",
    ))

    core = {"experience", "education", "skills"}
    missing_core = sorted(core - sections)
    checks.append(_check(
        "sections", "ATS readability", "Standard section headings",
        "pass" if not missing_core else ("warn" if len(missing_core) == 1 else "fail"),
        "Experience, Education and Skills headings were all detected." if not missing_core
        else "Not detected: " + ", ".join(s.title() for s in missing_core) + ".",
        "Use standard headings such as Experience, Education and Skills. ATS software looks for these exact words.",
    ))

    artifacts = len(_PRIVATE_USE.findall(text)) + len(_ARTIFACT.findall(text))
    checks.append(_check(
        "artifacts", "ATS readability", "Readable text (no icons or graphics)",
        "pass" if artifacts == 0 else ("warn" if artifacts <= 3 else "fail"),
        "All text was extracted cleanly." if artifacts == 0
        else f"{artifacts} unreadable fragment(s) found. These usually come from icons, symbols or graphics.",
        "Replace icons (phone, email, location symbols) with plain text labels.",
    ))

    if pages is not None:
        checks.append(_check(
            "pages", "ATS readability", "Length in pages",
            "pass" if pages <= 2 else "warn",
            f"The document has {pages} page{'s' if pages != 1 else ''}.",
            "Keep it to one page as a student or fresher, and at most two pages with experience.",
        ))

    # ---------------- Content ----------------

    if word_count < 250:
        length_status, length_detail = "fail", f"Only {word_count} words. The resume looks thin."
    elif word_count > 1000:
        length_status, length_detail = "warn", f"{word_count} words. Recruiters may skim past important points."
    else:
        length_status, length_detail = "pass", f"{word_count} words, a healthy length."

    checks.append(_check(
        "length", "Content", "Word count", length_status, length_detail,
        "Aim for roughly 350 to 800 words: enough detail without padding.",
    ))

    checks.append(_check(
        "summary", "Content", "Professional summary",
        "pass" if "summary" in sections else "warn",
        "A summary or profile section was found." if "summary" in sections else "No summary section was found.",
        "Add a 2 to 3 sentence summary that connects your strongest skills to the target role.",
    ))

    checks.append(_check(
        "projects_or_experience", "Content", "Projects or experience",
        "pass" if {"projects", "experience"} & sections else "fail",
        "Projects or experience are listed." if {"projects", "experience"} & sections else "No projects or experience section was found.",
        "Students should list 2 to 3 projects with the technologies used and what was built.",
    ))

    checks.append(_check(
        "bullets", "Content", "Bullet points",
        "pass" if len(bullets) >= 6 else ("warn" if bullets else "fail"),
        f"{len(bullets)} bullet points found." if bullets else "No bullet points were detected.",
        "Describe each project and role in 2 to 4 short bullet points rather than paragraphs.",
    ))

    first_person = len(re.findall(r"\b(I|me|my|myself)\b", text))
    checks.append(_check(
        "pronouns", "Content", "No first-person pronouns",
        "pass" if first_person <= 1 else "warn",
        "Written in the standard resume style." if first_person <= 1 else f"'I', 'me' or 'my' appears {first_person} times.",
        "Start bullets with verbs: 'Built a dashboard' instead of 'I built a dashboard'.",
    ))

    weak = [phrase for phrase in WEAK_PHRASES if phrase in lower]
    checks.append(_check(
        "weak_phrases", "Content", "Avoids weak phrases",
        "pass" if not weak else "warn",
        "No weak or generic phrases were found." if not weak else "Found: " + ", ".join(f"'{w}'" for w in weak[:5]) + ".",
        "Replace phrases like 'responsible for' with what you actually did, using an action verb.",
    ))

    # ---------------- Impact ----------------

    # Only sentence-like bullets are achievements; short list items
    # such as "English (Fluent)" or a certification name are not.
    achievements = [b for b in bullets if len(b.split()) >= 6]

    if achievements:
        verb_share = sum(1 for b in achievements if _first_word(b) in ACTION_VERBS) / len(achievements)
        numbers_share = sum(1 for b in achievements if _NUMBER.search(b)) / len(achievements)
    else:
        verb_share = numbers_share = 0.0

    checks.append(_check(
        "action_verbs", "Impact", "Bullets start with action verbs",
        "pass" if verb_share >= 0.7 else ("warn" if verb_share >= 0.4 else "fail"),
        f"{round(verb_share * 100)}% of achievement bullets start with a strong action verb.",
        "Begin every bullet with a past-tense verb such as Built, Designed, Automated or Improved.",
    ))

    checks.append(_check(
        "numbers", "Impact", "Measurable results",
        "pass" if numbers_share >= 0.3 else ("warn" if numbers_share > 0 else "fail"),
        f"{round(numbers_share * 100)}% of achievement bullets include a number (users, %, time, size).",
        "Where true, add numbers: how many users, how much faster, how many records. Never invent them.",
    ))

    long_bullets = [b for b in bullets if len(b.split()) > 35]
    checks.append(_check(
        "bullet_length", "Impact", "Concise bullets",
        "pass" if not long_bullets else "warn",
        "Bullets are a readable length." if not long_bullets else f"{len(long_bullets)} bullet(s) exceed 35 words.",
        "Keep bullets to one or two lines; split long ones into two points.",
    ))

    return checks


_POINTS = {"pass": 1.0, "warn": 0.5, "fail": 0.0}


def category_scores(checks):
    """Score each category 0-100 from its checks."""

    scores = {}

    for category in CATEGORIES:
        items = [c for c in checks if c["category"] == category]
        if items:
            scores[category] = round(sum(_POINTS[c["status"]] for c in items) / len(items) * 100)

    return scores


def overall_score(checks, keyword_coverage):
    """
    Estimated overall score: 35% keyword coverage, 65% rule checks
    (readability 25%, content 20%, impact 20%).
    An application-level estimate, not an official ATS score.
    """

    scores = category_scores(checks)

    weighted = (
        0.35 * float(keyword_coverage or 0)
        + 0.25 * scores.get("ATS readability", 0)
        + 0.20 * scores.get("Content", 0)
        + 0.20 * scores.get("Impact", 0)
    )

    return round(weighted)
