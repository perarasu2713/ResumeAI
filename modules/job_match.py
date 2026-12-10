"""
Job Match page (offline, no AI).

Jobscan-style comparison of a job description with the user's
profile and resume, using the built-in skills library. Instant,
free, and available even when the Gemini quota is used up.
"""

import streamlit as st

from components import ui
from services.job_match import match_job
from services.keyword_highlight import highlight_html


def _report(report):

    columns = st.columns(4)
    req, pref = report["required"], report["preferred"]

    cards = [
        ("Match score", f"{report['score']}%", ui.score_label(report["score"]), report["score"]),
        ("Required skills", f"{len(report['matched_required'])}/{len(req)}", "you have", None),
        ("Nice to have", f"{len(report['matched_preferred'])}/{len(pref)}", "you have", None),
        ("Your extra skills", len(report["extra_skills"]), "not asked for", None),
    ]

    for column, (label, value, hint, percent) in zip(columns, cards):
        with column:
            ui.stat_card(label, value, hint, percent)

    st.write("")

    col1, col2 = st.columns(2, gap="large")

    with col1:
        with st.container(border=True):
            st.markdown("**Required skills**")
            st.caption("✅ You have it")
            ui.chips(report["matched_required"], "success", "None yet")
            st.caption("⚠️ Missing")
            ui.chips(report["missing_required"], "warning", "Nothing missing")

    with col2:
        with st.container(border=True):
            st.markdown("**Nice-to-have skills**")
            st.caption("✅ You have it")
            ui.chips(report["matched_preferred"], "success", "None yet")
            st.caption("⚠️ Missing")
            ui.chips(report["missing_preferred"], "warning", "Nothing missing")

    if report["not_in_resume"]:
        ui.notice("📝", "In your profile but not in your resume: " + ", ".join(report["not_in_resume"])
                  + ". Mention them in the resume so an ATS can find them.")

    if report["notes"]:
        st.markdown("**Other requirements in the job**")
        for note in report["notes"]:
            st.markdown(f"- {note}")

    if report["extra_skills"]:
        with st.expander("Your skills the job does not mention"):
            ui.chips(report["extra_skills"], "neutral")
            st.caption("Keep the relevant ones; they can still set you apart.")

    with st.expander("🔍 See skills inside the job description"):
        st.html(
            '<div class="rai-card" style="font-size:14px; line-height:1.75;">'
            + highlight_html(
                st.session_state.get("match_jd", ""),
                report["matched_required"] + report["matched_preferred"],
                report["missing_required"] + report["missing_preferred"],
            )
            + "</div>"
        )

    st.markdown("**Next steps**")
    steps = []
    if report["missing_required"]:
        steps.append(f"Learn or show evidence of: {', '.join(report['missing_required'][:5])}. Add them to your resume only if you really have them.")
    if report["not_in_resume"]:
        steps.append("Regenerate your resume so it mentions every matching skill.")
    if report["score"] >= 75:
        steps.append("Strong match: tailor your cover letter and apply.")
    steps.append("Save this job in the Job Tracker to follow it up.")
    for step in steps:
        st.markdown(f"- {step}")


def render_job_match():

    ui.page_header(
        "🧩",
        "Job Match",
        "Compare any job description with your profile and resume in one second. "
        "Finds required and nice-to-have skills with a built-in skills library, no AI needed.",
        eyebrow="Instant Tools",
    )

    profile = st.session_state.get("user_profile") or {}

    with st.container(border=True):
        jd = st.text_area(
            "Job description",
            value=profile.get("job_description", ""),
            height=180,
            max_chars=15000,
            key="match_jd",
            placeholder="Paste the full job description...",
        )

        use_resume = st.checkbox(
            "Also check my generated resume",
            value=bool(st.session_state.get("generated_resume")),
            disabled=not st.session_state.get("generated_resume"),
            key="match_use_resume",
            help="Shows skills that are in your profile but missing from the resume text.",
        )

    if not jd.strip():
        st.write("")
        ui.empty_state("🧩", "Paste a job description", "Your match report appears here instantly.")
        return

    report = match_job(jd, profile, st.session_state.get("generated_resume", "") if use_resume else "")

    if not report["required"] and not report["preferred"]:
        ui.notice("ℹ️", "No known skills were found in this text. Paste the full job description, including the requirements.")
        return

    st.write("")
    _report(report)

    ui.notice("ℹ️", "The match score is an estimate based on a built-in skills list, not an official ATS score. "
                    "For a deeper AI review, use ATS Resume Analyzer.")
