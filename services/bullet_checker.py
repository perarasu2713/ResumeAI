"""
Resume Checker: instant, rule-based bullet analysis (no AI).

Inspired by line-by-line checkers such as Resume Worded and Rezi:
every bullet is graded for a strong opening verb, a measurable
result, length, pronouns, passive voice and clichés, and the whole
resume is checked for repeated verbs and buzzwords.

The checker never invents content: when a bullet has no number it
suggests adding one only if the user really has it.
"""

import re


VERB_BANK = {
    "Building": ["Built", "Developed", "Designed", "Created", "Implemented", "Engineered", "Programmed", "Launched", "Deployed", "Integrated", "Automated", "Configured"],
    "Improving": ["Improved", "Optimised", "Optimized", "Reduced", "Increased", "Accelerated", "Streamlined", "Enhanced", "Refactored", "Upgraded", "Simplified", "Resolved", "Fixed", "Debugged"],
    "Analysis": ["Analysed", "Analyzed", "Evaluated", "Tested", "Measured", "Researched", "Investigated", "Identified", "Modelled", "Modeled", "Validated", "Audited", "Forecasted"],
    "Leadership": ["Led", "Managed", "Coordinated", "Organised", "Organized", "Directed", "Mentored", "Supervised", "Planned", "Spearheaded", "Initiated", "Headed", "Owned"],
    "Communication": ["Presented", "Documented", "Wrote", "Authored", "Explained", "Trained", "Taught", "Negotiated", "Reported", "Published", "Demonstrated"],
    "Teamwork": ["Collaborated", "Partnered", "Contributed", "Supported", "Assisted", "Coordinated", "Facilitated", "Reviewed"],
    "Achievement": ["Achieved", "Won", "Earned", "Delivered", "Completed", "Exceeded", "Secured", "Ranked", "Awarded"],
}

STRONG_VERBS = {verb.lower() for verbs in VERB_BANK.values() for verb in verbs}
STRONG_VERBS |= {
    "added", "wrote", "set", "ran", "used", "migrated", "maintained", "scaled", "trained", "generated",
    "converted", "processed", "scraped", "visualised", "visualized", "styled", "containerised",
    "containerized", "hosted", "published", "prepared", "conducted", "handled", "established",
    "introduced", "produced", "translated", "standardised", "standardized", "monitored", "tracked",
    "cleaned", "collected", "structured", "stored", "secured", "edited", "drafted", "calculated",
}

WEAK_OPENERS = {
    "responsible for": "Start with what you did, e.g. “Managed…” or “Built…”.",
    "worked on": "Name the action: “Built”, “Developed”, “Tested”…",
    "worked with": "Name the action and the tool: “Built … using …”.",
    "helped": "Say what you did yourself: “Developed…”, “Tested…”, “Documented…”.",
    "assisted": "Say what you did yourself, or use “Collaborated with … to …”.",
    "involved in": "Name your part: “Designed…”, “Implemented…”.",
    "participated in": "Name your part, or the result you contributed to.",
    "duties included": "List achievements, not duties.",
    "tasked with": "Say what you achieved, not what you were asked to do.",
    "in charge of": "Use “Led” or “Managed”.",
    "did": "Use a specific verb.",
    "made": "Use a specific verb such as “Built” or “Created”.",
    "was": "Start with an action verb.",
    "got": "Use “Earned”, “Achieved” or “Secured”.",
}

CLICHES = [
    "hardworking", "hard-working", "team player", "go-getter", "synergy", "detail-oriented",
    "detail oriented", "passionate", "results-driven", "results driven", "dynamic",
    "self-motivated", "self motivated", "think outside the box", "proven track record",
    "highly motivated", "fast learner", "quick learner", "best of breed", "go-to person",
    "hit the ground running", "value add", "strategic thinker", "excellent communication skills",
]

PRONOUNS = re.compile(r"\b(i|me|my|mine|we|our|us)\b", re.IGNORECASE)
METRIC = re.compile(r"\d|%|₹|\$|\b(one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|lakh|crore|double[d]?|half)\b", re.IGNORECASE)
PASSIVE = re.compile(r"\b(was|were|been|being|is|are)\s+(\w+ed|built|done|made|given|written|taken|shown)\b", re.IGNORECASE)
BULLET_LINE = re.compile(r"^\s*(?:[-*•▪◦]|\d+[.)])\s+(.*\S)\s*$")


def _clean(text):
    return re.sub(r"[*_`]", "", text or "").strip()


# Sections whose bullets are facts, not achievements, so they are not graded.
NON_ACHIEVEMENT_SECTIONS = {
    "TECHNICAL SKILLS", "LANGUAGES", "CERTIFICATIONS", "EDUCATION",
    "INTERESTS", "HOBBIES", "REFERENCES", "CONTACT",
}


def _heading(line):
    """Section name if the line is a heading (Markdown '##' or a short ALL-CAPS line)."""

    from services.template_service import canonical_section_name

    stripped = line.strip()

    if stripped.startswith("#"):
        return canonical_section_name(stripped.lstrip("#").strip())

    plain = re.sub(r"[*_:`]", "", stripped)

    if plain and plain.upper() == plain and re.search(r"[A-Z]", plain) and len(plain.split()) <= 4 and not BULLET_LINE.match(line):
        return canonical_section_name(plain)

    return None


def extract_bullets(resume_text):
    """Achievement bullet lines from resume Markdown or plain text."""

    bullets = []
    section = None

    for line in (resume_text or "").splitlines():
        heading = _heading(line)

        if heading:
            section = heading
            continue

        if section in NON_ACHIEVEMENT_SECTIONS:
            continue

        match = BULLET_LINE.match(line)

        if match:
            text = _clean(match.group(1))

            # Skill rows such as "Languages: Python, SQL" are not achievements.
            if text and not re.match(r"^[A-Za-z &/]{2,30}:\s", text):
                bullets.append(text)

    return bullets


def first_word(text):
    match = re.match(r"[A-Za-z][A-Za-z'-]*", _clean(text))
    return match.group(0) if match else ""


def analyze_bullet(text):
    """Grade one bullet. Returns score 0-100, a grade and a list of issues."""

    text = _clean(text)
    lowered = text.lower()
    words = text.split()
    issues = []
    score = 100

    opener = next((phrase for phrase in WEAK_OPENERS if lowered.startswith(phrase + " ") or lowered == phrase), None)
    verb = first_word(text)

    if opener:
        issues.append({"code": "weak_verb", "message": f"Weak opening “{text[:len(opener)]}”. {WEAK_OPENERS[opener]}"})
        score -= 30
    elif verb.lower() not in STRONG_VERBS:
        issues.append({"code": "no_action_verb", "message": f"Start with a strong past-tense action verb instead of “{verb or text[:12]}”."})
        score -= 20

    if not METRIC.search(text):
        issues.append({"code": "no_metric", "message": "No result or number. If you have a real figure (users, time saved, %, marks), add it."})
        score -= 20

    if len(words) < 6:
        issues.append({"code": "too_short", "message": "Too short: add what you used and what it achieved."})
        score -= 20
    elif len(words) > 32:
        issues.append({"code": "too_long", "message": f"Too long ({len(words)} words): keep bullets under about 30 words."})
        score -= 15

    if PRONOUNS.search(text):
        issues.append({"code": "pronoun", "message": "Remove personal pronouns (I, my, we); resumes are written without them."})
        score -= 10

    if PASSIVE.search(text):
        issues.append({"code": "passive", "message": "Passive voice: say who did it, e.g. “Built…” rather than “was built…”."})
        score -= 10

    found = [c for c in CLICHES if re.search(r"\b" + re.escape(c) + r"\b", lowered)]
    if found:
        issues.append({"code": "cliche", "message": f"Cliché “{found[0]}”: show it with an example instead."})
        score -= 10

    score = max(0, min(100, score))

    return {
        "text": text,
        "verb": verb,
        "score": score,
        "grade": "Strong" if score >= 80 else "Good" if score >= 60 else "Needs work",
        "issues": issues,
    }


def analyze_resume(resume_text):
    """Whole-resume content check."""

    bullets = [analyze_bullet(b) for b in extract_bullets(resume_text)]
    text = _clean(resume_text)
    lowered = text.lower()

    verbs = {}
    for bullet in bullets:
        if bullet["verb"]:
            verbs.setdefault(bullet["verb"].lower(), 0)
            verbs[bullet["verb"].lower()] += 1

    repeated = sorted(((verb.title(), count) for verb, count in verbs.items() if count >= 3), key=lambda item: -item[1])
    cliches = sorted({c for c in CLICHES if re.search(r"\b" + re.escape(c) + r"\b", lowered)})

    def share(code_absent):
        if not bullets:
            return 0
        return round(sum(1 for b in bullets if all(i["code"] not in code_absent for i in b["issues"])) / len(bullets) * 100)

    overall = round(sum(b["score"] for b in bullets) / len(bullets)) if bullets else 0

    # Repetition and clichés lower the overall score slightly.
    overall = max(0, overall - 3 * len(repeated) - 3 * len(cliches))

    return {
        "bullets": bullets,
        "overall": overall,
        "word_count": len(text.split()),
        "bullet_count": len(bullets),
        "strong_verb_share": share({"weak_verb", "no_action_verb"}),
        "metric_share": share({"no_metric"}),
        "repeated_verbs": repeated,
        "cliches": cliches,
    }
