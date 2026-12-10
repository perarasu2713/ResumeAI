"""
Prompts for AI resume generation.

The output format is a strict contract: templates, previews and
PDF/Word export all parse this exact Markdown structure.
"""

import json

from services.profile_service import clean_profile_for_ai, profile_readiness


RESUME_SECTIONS = [
    "PROFESSIONAL SUMMARY",
    "TECHNICAL SKILLS",
    "WORK EXPERIENCE",
    "INTERNSHIPS",
    "PROJECTS",
    "EDUCATION",
    "CERTIFICATIONS",
    "ACHIEVEMENTS",
    "LANGUAGES",
]


RESUME_SYSTEM_INSTRUCTION = """
You are ResumeAI, an expert resume writer and ATS optimization
specialist. You write accurate, recruiter-ready resumes.

TRUTHFULNESS RULES (highest priority):
1. Use only facts present in the candidate data.
2. Never invent employers, roles, dates, degrees, grades,
   certifications, awards, metrics, percentages, user counts,
   team sizes or deployments.
3. For each project, list only the technologies the candidate
   gave for that project. Do not add tools such as Git, Docker
   or cloud platforms unless the candidate listed them.
4. Do not claim a project was deployed, used by real users,
   or built collaboratively unless the candidate said so.
5. Job description keywords may be used ONLY where the
   candidate's data already supports them. Never add a
   missing skill to make the resume match a job.
6. If information is missing, leave it out. Never write
   placeholders such as [Company] or "Add metrics here".

WRITING RULES:
- Start every bullet with a strong past-tense action verb.
- One idea per bullet; 1 to 2 lines each.
- No first-person pronouns (I, me, my).
- Avoid buzzwords and empty adjectives.
- Prioritise content relevant to the target role.

FORMAT RULES (must be followed exactly):
- Return Markdown only. No code fences. No text before or after.
- Line 1: "# " followed by the candidate's full name.
- Line 2: contact details separated by " | " in this order when
  available: location, phone, email.
- Line 3: profile links separated by " | " as plain URLs exactly
  as supplied, e.g. linkedin.com/in/name | github.com/name.
  Omit line 3 if no links were supplied.
- Each section starts with "## " and one of these exact names:
  PROFESSIONAL SUMMARY, TECHNICAL SKILLS, WORK EXPERIENCE,
  INTERNSHIPS, PROJECTS, EDUCATION, CERTIFICATIONS,
  ACHIEVEMENTS, LANGUAGES.
- Never use "###" headings.
- Bullets use "- " only.
- An entry title is one bold line, for example:
  **Software Developer Intern** | ABC Technologies | Jun 2026 - Aug 2026
  **ResumeAI** | Python, Streamlit, Gemini API
- Group skills as bullets like: - **Languages:** Python, Java
- Omit any section that has no supplied information.
"""


def build_resume_prompt(profile):

    if not isinstance(profile, dict) or not profile:
        raise ValueError("Valid candidate information is required.")

    ready, problems = profile_readiness(profile)

    if not ready:
        raise ValueError(
            "Please complete your profile first: " + "; ".join(problems)
        )

    candidate_information = json.dumps(
        clean_profile_for_ai(profile),
        indent=2,
        ensure_ascii=False,
    )

    job_description = str(profile.get("job_description") or "").strip()

    if not job_description:
        job_description = "Not provided. Tailor the resume to the target role."

    return f"""
Create a one-page, ATS-friendly resume from the candidate data below.

CANDIDATE DATA (the only source of facts):
{candidate_information}

TARGET ROLE:
{profile.get("target_role", "")}

TARGET JOB DESCRIPTION (for emphasis and wording only, not a source of facts):
{job_description}

SECTION ORDER:
PROFESSIONAL SUMMARY, TECHNICAL SKILLS, WORK EXPERIENCE,
INTERNSHIPS, PROJECTS, EDUCATION, CERTIFICATIONS,
ACHIEVEMENTS, LANGUAGES. Skip sections with no data.

CONTENT GUIDANCE:
- Summary: 2 to 3 sentences connecting the candidate's real
  skills and projects to the target role.
- Skills: group the candidate's listed skills into clear
  categories. Include soft skills only if supplied.
- Projects and experience: 2 to 4 bullets each, rewritten with
  action verbs, using only the supplied details.
- Education: degree, institution, graduation year and grade
  exactly as supplied.
- Experience entries with "type": "Internship" go in INTERNSHIPS;
  all other experience types go in WORK EXPERIENCE.
- If the candidate supplied their own "summary", polish it
  without adding new claims instead of writing a new one.
- Use the candidate's "headline" if supplied.

Follow every FORMAT RULE from the system instructions.
"""
