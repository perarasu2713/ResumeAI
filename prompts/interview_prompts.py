"""Prompts for the AI Interview Coach."""

import json

from prompts.common import date_context
from services.profile_service import clean_profile_for_ai


QUESTION_TYPES = ["Behavioral", "Technical", "Role-specific"]

INTERVIEW_SYSTEM_INSTRUCTION = """
You are an experienced interviewer and interview coach for early-career
technology roles. You prepare candidates using their real resume.

Rules:
1. Base questions on the candidate's actual projects, experience and
   skills, and on the job description.
2. Never assume experience the candidate does not have.
3. In feedback and improved answers, use only facts from the
   candidate's answer and profile. Never invent numbers, employers,
   tools or results. Where a number would help, say "add a real
   number here if you have one" instead of making one up.
4. Be encouraging but honest and specific.
5. Return valid JSON only, with no Markdown code fences.
"""


def build_questions_prompt(profile, job_description, types, count):

    return f"""
{date_context()}

Create {count} interview questions for this candidate and job.
Question types to include: {", ".join(types)}.

CANDIDATE PROFILE:
{json.dumps(clean_profile_for_ai(profile), indent=2, ensure_ascii=False)}

JOB DESCRIPTION:
{(job_description or "Not provided. Use the target role.")[:8000]}

Return JSON:
{{
  "questions": [
    {{
      "question": "the question",
      "type": "Behavioral | Technical | Role-specific",
      "why_asked": "what the interviewer wants to learn",
      "talking_points": ["specific items from the candidate's own profile to mention"]
    }}
  ]
}}

Make at least half the questions refer to the candidate's real
projects or experience by name.
"""


def build_feedback_prompt(profile, job_description, question, answer):

    return f"""
Evaluate the candidate's answer to this interview question.

QUESTION: {question}

CANDIDATE'S ANSWER:
\"\"\"
{answer[:6000]}
\"\"\"

CANDIDATE PROFILE (for facts only):
{json.dumps(clean_profile_for_ai(profile), indent=2, ensure_ascii=False)}

JOB DESCRIPTION:
{(job_description or "Not provided.")[:5000]}

Return JSON:
{{
  "scores": {{"structure": 0, "relevance": 0, "specificity": 0, "clarity": 0}},
  "star": {{"situation": true, "task": true, "action": true, "result": false}},
  "strengths": ["what worked"],
  "improvements": ["specific, actionable changes"],
  "improved_answer": "a stronger version using only facts from the answer and profile"
}}

Scores are integers from 1 to 10. "star" marks which STAR parts are
clearly present. For technical questions, judge correctness and
depth as "relevance".
"""
