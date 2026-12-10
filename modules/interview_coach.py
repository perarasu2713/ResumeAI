"""
Interview Coach.

Inspired by AI interview practice in Teal, Rezi and Jobscan:
questions are generated from the user's own resume and target job,
the user types an answer, and the coach scores it on the STAR
method and shows a stronger version built only from the user's facts.
"""

from html import escape

import streamlit as st

from components import ui
from prompts.interview_prompts import QUESTION_TYPES
from services.ai_errors import friendly_error_message, log_error
from services.export_utils import safe_filename
from services.interview_service import STAR_PARTS, evaluate_answer, generate_questions


TYPE_TONES = {"Behavioral": "primary", "Technical": "success", "Role-specific": "warning"}

SCORE_LABELS = {
    "structure": "Structure (STAR)",
    "relevance": "Relevance to the question",
    "specificity": "Specific details",
    "clarity": "Clarity and length",
}

TIPS = [
    "Answer with STAR: Situation, Task, Action, Result.",
    "Spend most of the answer on your own actions, using “I”, not “we”.",
    "End with a result. Use a real number only if you have one.",
    "Aim for 1–2 minutes spoken: about 150–250 words.",
]


def questions_text(questions, name=""):
    """Plain-text question bank for download."""

    lines = [f"Interview practice questions{' for ' + name if name else ''}", ""]

    for number, item in enumerate(questions, start=1):
        lines.append(f"{number}. [{item['type']}] {item['question']}")

        if item.get("why_asked"):
            lines.append(f"   Why it is asked: {item['why_asked']}")

        for point in item.get("talking_points", []):
            lines.append(f"   - {point}")

        lines.append("")

    return "\n".join(lines)


def _generate(profile, job_description, types, count):

    try:
        with st.spinner("Preparing questions from your resume and the job..."):
            questions = generate_questions(profile, job_description, types, count)

        st.session_state["interview_questions"] = questions
        st.session_state["interview_selected"] = 0
        st.session_state["interview_feedback"] = {}
        st.session_state["interview_flash"] = f"{len(questions)} questions ready. Pick one to practise."
        st.rerun()

    except Exception as error:
        log_error("Interview question generation failed", error)
        st.error(friendly_error_message(error))


def _select(index):
    st.session_state["interview_selected"] = index


def _question_list(questions):

    selected = st.session_state.get("interview_selected", 0)

    for index, item in enumerate(questions):

        with st.container(border=True):
            st.html(
                f'<div style="display:flex; gap:8px; align-items:center; margin-bottom:4px;">'
                f'{ui.pill(item["type"], TYPE_TONES.get(item["type"], "neutral"))}'
                f'<span style="color:#667085; font-size:12px;">Question {index + 1}</span>'
                + (ui.pill("Practising", "primary") if index == selected else "")
                + (ui.pill("Answered", "success") if index in st.session_state.get("interview_feedback", {}) else "")
                + f'</div><div style="font-weight:600; font-size:15px; color:#101828;">{escape(item["question"])}</div>'
            )

            with st.expander("Why it's asked & what to mention"):
                if item.get("why_asked"):
                    st.caption(item["why_asked"])
                for point in item.get("talking_points", []):
                    st.markdown(f"- {point}")

            st.button(
                "Practise this question",
                key=f"interview_pick_{index}",
                icon="🎤",
                on_click=_select,
                args=(index,),
                disabled=index == selected,
            )


def _feedback_view(feedback):

    overall = feedback["overall"]

    col1, col2 = st.columns([1, 2], gap="large")

    with col1:
        ui.stat_card("Answer score", f"{overall}/100", ui.score_label(overall), percent=overall)

        st.markdown("**STAR check**")
        st.html(
            '<div style="display:flex; flex-wrap:wrap; gap:6px;">'
            + "".join(
                ui.pill(("✓ " if feedback["star"][part] else "✗ ") + part.title(), "success" if feedback["star"][part] else "warning")
                for part in STAR_PARTS
            )
            + "</div>"
        )

    with col2:
        for name, label in SCORE_LABELS.items():
            value = feedback["scores"][name]
            st.progress(value / 10, text=f"{label}: {value}/10")

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**✅ What worked**")
        for item in feedback["strengths"] or ["—"]:
            st.markdown(f"- {item}")

    with col2:
        st.markdown("**🛠️ How to improve**")
        for item in feedback["improvements"] or ["—"]:
            st.markdown(f"- {item}")

    if feedback.get("improved_answer"):
        st.markdown("**✨ A stronger version, using only your facts**")
        st.html(
            '<div class="rai-card" style="font-size:14px; line-height:1.7; white-space:pre-wrap;">'
            + escape(feedback["improved_answer"])
            + "</div>"
        )
        st.caption("Say it in your own words. Replace any “[add a number]” note with a real figure, or remove it.")


def _practice(profile, job_description, questions):

    index = min(st.session_state.get("interview_selected", 0), len(questions) - 1)
    item = questions[index]

    ui.section_title("Practise", f"Question {index + 1} of {len(questions)}")

    with st.container(border=True):
        st.html(
            f'{ui.pill(item["type"], TYPE_TONES.get(item["type"], "neutral"))}'
            f'<div style="font-weight:700; font-size:17px; color:#101828; margin-top:8px;">{escape(item["question"])}</div>'
        )

        answer = st.text_area(
            "Your answer",
            key=f"interview_answer_{index}",
            height=200,
            max_chars=4000,
            placeholder="Type your answer as you would say it. Use a real example from your projects, internship or studies.",
        )

        words = len(answer.split())
        st.caption(f"{words} words · about {max(1, round(words / 130))} min spoken" if words else "Aim for 150–250 words.")

        if st.button("Get feedback", type="primary", icon="🧑‍🏫", key=f"interview_eval_{index}"):
            try:
                with st.spinner("Your coach is reviewing the answer..."):
                    feedback = evaluate_answer(profile, job_description, item["question"], answer)

                st.session_state.setdefault("interview_feedback", {})[index] = feedback

            except ValueError as error:
                st.warning(str(error))
            except Exception as error:
                log_error("Interview feedback failed", error)
                st.error(friendly_error_message(error))

    feedback = st.session_state.get("interview_feedback", {}).get(index)

    if feedback:
        st.write("")
        _feedback_view(feedback)


def render_interview_coach():

    ui.page_header(
        "🎤",
        "Interview Coach",
        "Practise questions built from your own resume and target job. "
        "Type an answer and get STAR-method feedback with a stronger version.",
        eyebrow="AI Career Tools",
    )

    profile = ui.require_ready_profile("prepare interview questions")

    if profile is None:
        return

    flash = st.session_state.pop("interview_flash", None)
    if flash:
        st.success(flash)

    left, right = st.columns([1.6, 1], gap="large")

    with left:
        with st.container(border=True):
            job_description = st.text_area(
                "Target job description (recommended)",
                value=profile.get("job_description", ""),
                height=140,
                max_chars=15000,
                key="interview_jd",
                placeholder="Paste the job description so questions match the role.",
            )

            col1, col2 = st.columns([2, 1])
            with col1:
                types = st.pills("Question types", QUESTION_TYPES, selection_mode="multi", default=QUESTION_TYPES, key="interview_types")
            with col2:
                count = st.slider("Questions", 3, 12, 6, key="interview_count")

            has_questions = bool(st.session_state.get("interview_questions"))

            if st.button("New questions" if has_questions else "Generate questions", type="primary", icon="✨", use_container_width=True):
                if not types:
                    st.error("Choose at least one question type.")
                else:
                    _generate(profile, job_description, types, count)

    with right:
        st.html(
            '<div class="rai-card"><div class="rai-tips-title">How to answer well</div>'
            + "".join(f'<div class="rai-tip"><span>{escape(t)}</span></div>' for t in TIPS)
            + "</div>"
        )

    questions = st.session_state.get("interview_questions")

    if not questions:
        st.write("")
        ui.empty_state("🎤", "No questions yet", "Choose question types and click Generate questions to start practising.")
        return

    st.write("")

    tab_practice, tab_questions = st.tabs(["Practise", f"All questions ({len(questions)})"])

    with tab_practice:
        _practice(profile, job_description, questions)

    with tab_questions:
        _question_list(questions)

        st.download_button(
            "Download question bank (TXT)",
            data=questions_text(questions, profile.get("full_name", "")),
            file_name=safe_filename(profile.get("full_name", ""), "Interview_Questions", extension="txt"),
            mime="text/plain",
            icon="⬇️",
        )

    ui.notice("ℹ️", "Scores are practice guidance from an AI coach, not a prediction of any interview result.")
