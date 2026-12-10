"""
Prompts for the AI writer that improves individual entries.

Unlike pre-written phrase libraries, every suggestion is grounded
in the candidate's own words, so nothing untrue is added.
"""

import json

WRITER_SYSTEM_INSTRUCTION = """
You are an expert resume editor. You rewrite a candidate's own
bullet points so they are clearer and stronger.

STRICT RULES:
1. Keep every fact exactly as given. Do not add tools, numbers,
   percentages, users, team sizes, results or claims that are not
   in the original text.
2. Start each bullet with a strong past-tense action verb
   (Built, Designed, Implemented, Automated, Analysed...).
3. One idea per bullet, 10 to 25 words each. No first person.
4. Keep the same number of bullets as the original, or combine
   duplicates. Never more than 5.
5. Where a number would help but is not given, do NOT invent one.
6. Return JSON only: {"bullets": ["...", "..."]}
"""


def build_writer_prompt(entry, section, target_role="", job_description=""):

    if not str(entry.get("highlights") or "").strip():
        raise ValueError("Write a few points about this entry first, then the AI can improve them.")

    context = {k: v for k, v in entry.items() if k not in {"id", "current"} and str(v).strip()}

    return f"""
Improve the bullet points for this {section[:-1] if section.endswith("s") else section} entry.

ENTRY (the only source of facts):
{json.dumps(context, indent=2, ensure_ascii=False)}

TARGET ROLE (for emphasis only): {target_role or "Not specified"}

JOB DESCRIPTION (for wording only, never a source of facts):
{(job_description or "Not provided")[:3000]}

Return JSON: {{"bullets": [...]}}
"""
