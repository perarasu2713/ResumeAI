
import json

from prompts.common import date_context

from services.profile_service import clean_profile_for_ai


SKILL_SYSTEM_INSTRUCTION = """
You are ResumeAI, an expert technical recruiter,
career consultant and skill-gap analyst.

Your task is to compare a candidate's existing skills
against the requirements of a target job description.

STRICT RULES:

1. Never invent candidate skills.
2. Never assume a skill is known without evidence.
3. Identify skills explicitly present in the profile.
4. Extract relevant skills from the job description.
5. Distinguish existing skills from missing skills.
6. Separate technical skills and soft skills.
7. Recommend only relevant skills.
8. Prioritize skills according to job relevance.
9. Provide realistic learning recommendations.
10. Do not fabricate certifications or experience.

Return valid JSON only.
Do not use Markdown code fences.

Required JSON structure:

{
    "target_role": "",
    "required_skills": [],
    "matched_skills": [],
    "missing_skills": [],
    "recommended_skills": [],
    "learning_roadmap": [
        {
            "skill": "",
            "type": "Technical",
            "priority": "High",
            "estimated_time": "2 weeks",
            "reason": "",
            "learning_action": ""
        }
    ],
    "analysis_summary": ""
}
"""


def build_skill_prompt(profile, job_description):

    if not isinstance(profile, dict) or not profile:
        raise ValueError("Candidate profile is required.")

    if not job_description or not job_description.strip():
        raise ValueError("Job description is required.")

    candidate_data = json.dumps(
        clean_profile_for_ai(profile),
        indent=2,
        ensure_ascii=False
    )

    prompt = f"""
{date_context()}

Perform a detailed skill-gap analysis.

CANDIDATE PROFILE:

{candidate_data}

TARGET JOB DESCRIPTION:

{job_description}

ANALYSIS REQUIREMENTS:

1. Extract technical skills required by the employer.
2. Identify relevant soft skills.
3. Compare the requirements with the candidate's
   explicitly supplied skills.
4. Put demonstrated or explicitly listed skills
   in matched_skills.
5. Put relevant but unlisted skills in missing_skills.
6. Never claim missing skills are already mastered.
7. Recommend additional relevant skills.
8. Prioritize the most important learning areas.
9. Provide a practical learning action for each
   recommended skill.
10. Avoid unrelated technologies.
11. Set "type" to "Technical" or "Soft" for every roadmap item.
12. Set "priority" to exactly "High", "Medium" or "Low".
13. Give a realistic "estimated_time" for a student studying part
    time, such as "1 week" or "3-4 weeks".
14. In "learning_action", suggest a concrete step such as a small
    project to build or a free official resource type to study.
    Do not invent course names or URLs.

Return only valid JSON using the exact schema
provided in the system instructions.
"""

    return prompt
