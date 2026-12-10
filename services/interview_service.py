"""
AI Interview Coach: questions from the candidate's resume and the
job, and STAR-based feedback on typed answers.
"""

from prompts.interview_prompts import (
    INTERVIEW_SYSTEM_INSTRUCTION,
    QUESTION_TYPES,
    build_feedback_prompt,
    build_questions_prompt,
)
from services.ai_errors import AIServiceError
from services.gemini_service import generate_text
from services.json_utils import bounded_int, parse_json_object, text_list


SCORE_NAMES = ["structure", "relevance", "specificity", "clarity"]
STAR_PARTS = ["situation", "task", "action", "result"]


def parse_questions(response_text):

    data = parse_json_object(response_text, "questions")
    questions = []

    for item in data.get("questions") or []:
        if not isinstance(item, dict) or not str(item.get("question") or "").strip():
            continue

        kind = str(item.get("type") or "Behavioral").strip()

        questions.append({
            "question": str(item["question"]).strip(),
            "type": kind if kind in QUESTION_TYPES else "Behavioral",
            "why_asked": str(item.get("why_asked") or "").strip(),
            "talking_points": text_list(item.get("talking_points"), 5),
        })

    if not questions:
        raise AIServiceError("No interview questions were returned. Please try again.")

    return questions


def generate_questions(profile, job_description="", types=None, count=6):

    types = [t for t in (types or QUESTION_TYPES) if t in QUESTION_TYPES] or QUESTION_TYPES
    count = bounded_int(count, 3, 12, 6)

    response = generate_text(
        prompt=build_questions_prompt(profile, job_description, types, count),
        system_instruction=INTERVIEW_SYSTEM_INSTRUCTION,
    )

    return parse_questions(response)[:count]


def parse_feedback(response_text):

    data = parse_json_object(response_text, "feedback")

    raw_scores = data.get("scores") if isinstance(data.get("scores"), dict) else {}
    scores = {name: bounded_int(raw_scores.get(name), 1, 10, 5) for name in SCORE_NAMES}

    raw_star = data.get("star") if isinstance(data.get("star"), dict) else {}
    star = {
        part: str(raw_star.get(part)).lower() in {"true", "yes", "1"}
        for part in STAR_PARTS
    }

    return {
        "scores": scores,
        "overall": round(sum(scores.values()) / len(scores) * 10),
        "star": star,
        "strengths": text_list(data.get("strengths"), 5),
        "improvements": text_list(data.get("improvements"), 5),
        "improved_answer": str(data.get("improved_answer") or "").strip(),
    }


def evaluate_answer(profile, job_description, question, answer):

    if len((answer or "").split()) < 15:
        raise ValueError("Write a fuller answer (at least 15 words) so the coach can give useful feedback.")

    response = generate_text(
        prompt=build_feedback_prompt(profile, job_description, question, answer),
        system_instruction=INTERVIEW_SYSTEM_INSTRUCTION,
    )

    return parse_feedback(response)
