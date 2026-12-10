
import json

from services.profile_service import clean_profile_for_ai


COVER_LETTER_SYSTEM_INSTRUCTION = """
You are ResumeAI, an expert career consultant,
professional cover letter writer and recruitment specialist.

Your responsibility is to create personalized,
professional and compelling cover letters.

STRICT RULES:

1. Use only verified information supplied by the candidate.
2. Never invent work experience.
3. Never invent company experience.
4. Never fabricate achievements or qualifications.
5. Never claim the candidate has skills that are not supplied.
6. Match the candidate's actual skills with the job requirements.
7. Maintain a professional and natural tone.
8. Avoid generic and repetitive statements.
9. Keep the letter concise and recruiter-friendly.
10. Do not invent a hiring manager's name.

For freshers:
- Highlight relevant academic projects.
- Emphasize technical knowledge.
- Include internships only when supplied.
- Highlight relevant certifications.
- Explain enthusiasm for the target position.

Return only the completed cover letter.
"""


TONES = {
    "Professional": "confident, polished and businesslike",
    "Enthusiastic": "warm and energetic, showing genuine interest, without exaggeration",
    "Formal": "traditional and respectful, suitable for government, banking or academia",
    "Concise": "direct and to the point, with short sentences",
}

LENGTHS = {
    "Short": "about 180-220 words in 3 paragraphs",
    "Standard": "about 250-320 words in 4 paragraphs",
    "Detailed": "about 350-420 words in 4-5 paragraphs",
}


def build_cover_letter_prompt(
    profile,
    company_name,
    job_title,
    job_description,
    hiring_manager="",
    current_date="",
    tone="Professional",
    length="Standard",
    highlights=None,
):

    if not isinstance(profile, dict) or not profile:
        raise ValueError("Candidate profile is required.")

    if not company_name.strip():
        raise ValueError("Company name is required.")

    if not job_title.strip():
        raise ValueError("Target job title is required.")

    if not job_description.strip():
        raise ValueError("Job description is required.")

    candidate_information = json.dumps(
        clean_profile_for_ai(profile),
        indent=2,
        ensure_ascii=False
    )

    prompt = f"""
Create a professional, personalized cover letter.

CANDIDATE INFORMATION:

{candidate_information}

APPLICATION DETAILS:

Company Name: {company_name}

Job Title: {job_title}

Hiring Manager: {hiring_manager if hiring_manager else "Hiring Manager"}

JOB DESCRIPTION:

{job_description}

DATE:
Use this exact application date: {current_date}
Do not invent, modify or estimate the date.

COVER LETTER STRUCTURE:

1. Candidate contact information.
2. Date.
3. Hiring manager or recruitment team.
4. Company name.
5. Subject line.
6. Professional opening paragraph.
7. Relevant technical skills and qualifications.
8. Relevant academic projects or internship experience,
   only when supplied.
9. Explanation of how the candidate fits the position.
10. Professional closing paragraph.
11. Candidate name.

WRITING REQUIREMENTS:

- Personalize the letter for the company and role.
- Match relevant skills to the job requirements.
- Use information from the candidate profile.
- Do not invent experience, metrics or achievements.
- Do not claim knowledge of the company's products
  or achievements unless supplied.
- Use natural professional English.
- Tone: {TONES.get(tone, TONES["Professional"])}.
- Length: {LENGTHS.get(length, LENGTHS["Standard"])}.
{"- Give special attention to these items from the candidate data: " + "; ".join(highlights) + "." if highlights else ""}
- Avoid unnecessary headings inside the letter.

Return the complete cover letter in Markdown.
Do not include explanations outside the letter.
"""

    return prompt
