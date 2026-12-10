"""
Prompt for importing an existing resume into a ResumeAI profile.
"""

PROFILE_IMPORT_SYSTEM_INSTRUCTION = """
You extract structured data from resume text.

Rules:
1. Copy information exactly as it appears in the resume.
2. Never invent, guess or improve any value.
3. If a value is not present, use an empty string "" or an empty list [].
4. Do not rewrite bullet points; copy them as written.
5. Return one valid JSON object only, with no Markdown code fences.
"""


def build_profile_import_prompt(resume_text):

    if not resume_text or not resume_text.strip():
        raise ValueError("The resume text is empty.")

    return f"""
Extract the candidate's information from this resume.

RESUME TEXT:
\"\"\"
{resume_text[:20000]}
\"\"\"

Return JSON with exactly this structure:

{{
  "full_name": "",
  "headline": "",
  "email": "",
  "phone": "",
  "location": "",
  "linkedin": "",
  "github": "",
  "portfolio": "",
  "summary": "",
  "technical_skills": "comma separated programming languages, frameworks and technical skills",
  "tools": "comma separated tools and platforms",
  "soft_skills": "comma separated soft skills",
  "education": [
    {{"degree": "", "field": "", "institution": "", "location": "", "start": "", "end": "", "grade": "", "coursework": ""}}
  ],
  "experience": [
    {{"type": "Internship | Full-time | Part-time | Freelance | Volunteer", "title": "", "company": "", "location": "", "start": "", "end": "", "current": false, "highlights": ["bullet copied exactly"]}}
  ],
  "projects": [
    {{"name": "", "role": "", "technologies": "", "link": "", "start": "", "end": "", "highlights": ["bullet copied exactly"]}}
  ],
  "certifications": [{{"name": "", "issuer": "", "date": "", "link": ""}}],
  "achievements": [{{"title": "", "date": "", "details": ""}}],
  "languages": [{{"language": "", "proficiency": "Native | Fluent | Professional | Intermediate | Basic"}}]
}}

Use empty lists for sections that are not in the resume.
"""
