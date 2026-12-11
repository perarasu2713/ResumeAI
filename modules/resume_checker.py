"""
Resume Checker page (no AI).

Instant line-by-line review of every bullet, in the style of
Resume Worded and Rezi: strong verbs, measurable results, length,
pronouns, passive voice and clichés, plus an action-verb bank.
Works even when the Gemini quota is used up.
"""

from html import escape

import streamlit as st

from components import ui
from services.bullet_checker import VERB_BANK, analyze_resume
from services.resume_parser import extract_resume


GRADE_TONES = {"Strong": "success", "Good": "primary", "Needs work": "warning"}


def resume_source(key):
    """Let the user pick the generated resume, pasted text or an uploaded file. Returns text."""

    generated = st.session_state.get("generated_resume", "")
    options = (["My ResumeAI resume"] if generated else []) + ["Paste text", "Upload a file"]

    source = st.segmented_control("Resume to check", options, default=options[0], key=f"{key}_source") or options[0]

    if source == "My ResumeAI resume":
        st.caption("Checking the resume you generated in ResumeAI.")
        return generated

    if source == "Paste text":
        return st.text_area("Resume text", height=220, max_chars=30000, key=f"{key}_paste",
                            placeholder="Paste your resume. Bullets should start with -, • or *.")

    uploaded = st.file_uploader("Resume file (PDF or Word, up to 10 MB)", key=f"{key}_upload")

    if uploaded is None:
        return ""

    try:
        return extract_resume(uploaded)["text"]
    except Exception as error:
        st.error(str(error) if isinstance(error, ValueError) else "This file could not be read. Try a PDF or Word file.")
        return ""


def _summary(result):

    columns = st.columns(4)
    cards = [
        ("Content score", f"{result['overall']}/100", ui.score_label(result["overall"]), result["overall"]),
        ("Bullets checked", result["bullet_count"], f"{result['word_count']} words in total", None),
        ("Strong opening verbs", f"{result['strong_verb_share']}%", "of bullets", result["strong_verb_share"]),
        ("Bullets with a result", f"{result['metric_share']}%", "number, % or outcome", result["metric_share"]),
    ]

    for column, (label, value, hint, percent) in zip(columns, cards):
        with column:
            ui.stat_card(label, value, hint, percent)


def _overview(result):

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**🔁 Verbs used 3 or more times**")
        if result["repeated_verbs"]:
            ui.chips([f"{verb} ×{count}" for verb, count in result["repeated_verbs"]], "warning")
            st.caption("Vary them with the verb bank below so each bullet reads fresh.")
        else:
            st.caption("No overused verbs. Good variety.")

    with col2:
        st.markdown("**🚫 Clichés found**")
        if result["cliches"]:
            ui.chips(result["cliches"], "warning")
            st.caption("Recruiters skip these. Replace them with a concrete example.")
        else:
            st.caption("No clichés found.")


def _bullets(result, show):

    bullets = result["bullets"]

    if show == "Needs work only":
        bullets = [b for b in bullets if b["grade"] == "Needs work"]

    if not bullets:
        st.success("No bullets need work. Nice!")
        return

    for bullet in sorted(bullets, key=lambda b: b["score"]):
        issues = "".join(
            f'<div style="color:#475467; font-size:13px; margin-top:4px;">• {escape(issue["message"])}</div>'
            for issue in bullet["issues"]
        ) or '<div style="color:#0b7d71; font-size:13px; margin-top:4px;">✓ Strong bullet: action verb, result and good length.</div>'

        badge = ui.pill(f"{bullet['score']} · {bullet['grade']}", GRADE_TONES[bullet["grade"]])

        st.html(
            '<div class="rai-card" style="padding:14px 18px; margin-bottom:10px;">'
            '<div style="display:flex; justify-content:space-between; gap:12px; align-items:flex-start;">'
            f'<div style="font-size:14px; color:#101828; font-weight:500;">{escape(bullet["text"])}</div>'
            f'<div style="white-space:nowrap;">{badge}</div>'
            f'</div>{issues}</div>'
        )


def _verb_bank():

    with st.expander("📚 Action verb bank"):
        st.caption("Use the verb that honestly describes what you did.")
        for category, verbs in VERB_BANK.items():
            st.markdown(f"**{category}**")
            ui.chips(sorted(set(verbs)), "primary")


def render_resume_checker():

    ui.page_header(
        "✅",
        "Resume Checker",
        "Instant line-by-line feedback on every bullet: action verbs, results, length, "
        "pronouns, passive voice and clichés. Runs on your device, no AI needed.",
        eyebrow="Instant Tools",
    )

    with st.container(border=True):
        text = resume_source("checker")

    if not (text or "").strip():
        st.write("")
        ui.empty_state("✅", "Nothing to check yet", "Generate a resume, paste your resume text or upload a PDF or Word file.")
        _verb_bank()
        return

    result = analyze_resume(text)

    if not result["bullets"]:
        ui.notice("ℹ️", "No bullet points found. Achievements should be written as bullets starting with -, • or *.")
        _verb_bank()
        return

    st.write("")
    _summary(result)
    st.write("")
    _overview(result)

    ui.section_title("Bullet by bullet", "Weakest first")

    show = st.segmented_control("Show", ["All bullets", "Needs work only"], default="All bullets", key="checker_show") or "All bullets"
    _bullets(result, show)

    _verb_bank()

    ui.notice("ℹ️", "This is an automatic writing check, not an official ATS score. "
                    "Add numbers only when they are true.")
