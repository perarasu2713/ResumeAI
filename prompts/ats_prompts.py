"""
Prompts for the ATS and HR panel review.

The AI plays three reviewers that real applications pass through:
an ATS parser, a recruiter doing a quick first scan, and the
hiring manager judging technical fit. Rule-based checks and keyword
coverage are calculated in Python, not by the AI.
"""

from prompts.common import date_context


ATS_SYSTEM_INSTRUCTION = """
You are a hiring panel reviewing one resume for one job:
1. an Applicant Tracking System (ATS) parsing specialist,
2. an experienced technical recruiter doing a quick first scan,
3. the hiring manager for the role.

Rules:
1. Use only information in the resume and the job description.
2. Never claim the candidate has a skill the resume does not show.
3. Never invent experience, employers, numbers or achievements.
4. In rewrites, keep every fact from the original bullet. Do not
   add numbers that are not in it; instead, mention in "reason"
   that a real number could be added if the candidate has one.
5. Be honest and specific. Praise what is strong; name real gaps.
6. If the resume text contains meaningless fragments (for example
   "/ne" or "/gtb"), they usually come from icons or graphics that
   ATS software cannot read. Say so plainly in formatting_feedback
   instead of calling them typing mistakes.
7. Scores are integers from 0 to 100.
8. Return valid JSON only, with no Markdown code fences.
"""


def build_ats_prompt(resume_text, job_description):

    return f"""
{date_context()}

Review this resume for the job below.

RESUME:
\"\"\"
{resume_text[:25000]}
\"\"\"

JOB DESCRIPTION:
\"\"\"
{job_description[:10000]}
\"\"\"

Return one JSON object with exactly these fields:

{{
  "required_keywords": ["8 to 20 concise skills, tools or qualifications the job asks for"],
  "panel": {{
    "ats_parser": {{
      "score": 0,
      "verdict": "one sentence on how reliably software can read this resume",
      "findings": ["specific parsing observations"]
    }},
    "recruiter": {{
      "score": 0,
      "shortlist": "Yes | Maybe | No",
      "first_impression": "what a recruiter notices in the first 10 seconds",
      "strengths": ["..."],
      "concerns": ["..."]
    }},
    "hiring_manager": {{
      "score": 0,
      "technical_fit": "one or two sentences on fit for this role",
      "strengths": ["..."],
      "gaps": ["..."],
      "interview_questions": ["3 questions this manager would likely ask, based on the resume"]
    }}
  }},
  "section_feedback": [
    {{"section": "Summary | Skills | Experience | Projects | Education | Other",
      "rating": "Strong | Good | Needs work",
      "feedback": "specific, actionable"}}
  ],
  "bullet_rewrites": [
    {{"original": "a weak bullet copied exactly from the resume",
      "improved": "the same facts, stronger wording",
      "reason": "why it is better"}}
  ],
  "red_flags": ["serious issues only, or an empty list"],
  "strengths": ["overall strengths relevant to this job"],
  "recommendations": ["the most valuable improvements, most important first"],
  "formatting_feedback": ["layout and formatting observations"],
  "summary": "a concise overall assessment"
}}

Give up to 3 bullet_rewrites, choosing the weakest real bullets.
If the job description lacks detail, say so in the summary.
"""
