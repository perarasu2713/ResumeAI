"""
Skill Gap Intelligence page.

Compares the profile with a job description and shows matched
skills, skills to develop and a prioritised learning roadmap, with
a downloadable PDF report.
"""

import json
from html import escape

import streamlit as st

from components import ui
from services.ai_errors import friendly_error_message, log_error
from services.export_utils import safe_filename
from services.profile_service import primary_education
from services.report_export import build_skill_report_pdf, sort_roadmap
from services.skill_suggestions_service import generate_skill_suggestions


PRIORITY_TONES = {"High": "warning", "Medium": "primary", "Low": "neutral"}


def _roadmap_card(item):

    priority = str(item.get("priority") or "Medium").title()
    skill_type = str(item.get("type") or "Technical").title()
    time = str(item.get("estimated_time") or "").strip()

    pills = ui.pill(f"{priority} priority", PRIORITY_TONES.get(priority, "neutral")) + " " + ui.pill(skill_type, "neutral")

    if time:
        pills += " " + ui.pill(f"⏱ {time}", "neutral")

    st.html(
        f"""
        <div class="rai-card" style="margin-bottom:10px;">
            <div style="display:flex; justify-content:space-between; gap:10px; flex-wrap:wrap; align-items:center;">
                <div class="rai-card-title" style="margin:0;">{escape(str(item.get("skill", "Skill")))}</div>
                <div>{pills}</div>
            </div>
            <div class="rai-card-text" style="margin-top:8px;">{escape(str(item.get("reason", "")))}</div>
            <div class="rai-card-text" style="margin-top:6px;"><b style="color:#4f46e5;">Next step:</b> {escape(str(item.get("learning_action", "")))}</div>
        </div>
        """
    )


def _results(result, profile):

    ui.section_title("Your skill analysis", "Estimate based on your profile and the job description")

    match = result.get("match_percentage", 0)
    matched = result.get("matched_skills", [])
    missing = result.get("missing_skills", [])

    col1, col2, col3 = st.columns(3)

    with col1:
        ui.stat_card("Skill match", f"{match}%", ui.score_label(match), match)
    with col2:
        ui.stat_card("Matched skills", str(len(matched)), "Skills you already show")
    with col3:
        ui.stat_card("Skills to develop", str(len(missing)), "Gaps for this job")

    if result.get("analysis_summary"):
        st.write("")
        ui.notice("🧠", result["analysis_summary"])

    st.write("")
    left, right = st.columns(2, gap="large")

    with left:
        st.markdown("**✅ Skills you have**")
        ui.chips(matched, "success", "No matching skills were found.")

    with right:
        st.markdown("**📚 Skills to develop**")
        ui.chips(missing, "warning", "No major gaps found.")

    recommended = [s for s in result.get("recommended_skills", []) if s not in missing]

    if recommended:
        st.markdown("**💡 Also worth learning**")
        ui.chips(recommended, "primary")

    roadmap = sort_roadmap(result.get("learning_roadmap") or [])

    if roadmap:
        ui.section_title("Learning roadmap", "Highest priority first")

        technical = [i for i in roadmap if str(i.get("type", "Technical")).title() != "Soft"]
        soft = [i for i in roadmap if str(i.get("type", "")).title() == "Soft"]

        tabs = st.tabs([f"Technical ({len(technical)})", f"Soft skills ({len(soft)})"])

        with tabs[0]:
            for item in technical:
                _roadmap_card(item)
            if not technical:
                st.caption("No technical gaps in the roadmap.")

        with tabs[1]:
            for item in soft:
                _roadmap_card(item)
            if not soft:
                st.caption("No soft-skill gaps in the roadmap.")

    ui.section_title("Download", "")

    name = profile.get("full_name", "")
    col1, col2 = st.columns(2)

    with col1:
        try:
            st.download_button(
                "Download PDF report",
                data=build_skill_report_pdf(result, name, profile.get("target_role", "")),
                file_name=safe_filename(name, "Skill_Gap_Report", extension="pdf"),
                mime="application/pdf", type="primary", icon="⬇️", use_container_width=True,
            )
        except Exception as error:
            log_error("Skill report PDF failed", error)
            st.error("The PDF report could not be created.")

    with col2:
        st.download_button(
            "Download data (JSON)",
            data=json.dumps(result, indent=2, ensure_ascii=False),
            file_name=safe_filename(name, "Skill_Analysis", extension="json"),
            mime="application/json", icon="🗂️", use_container_width=True,
        )


def render_skill_suggestions():

    st.session_state.setdefault("skill_analysis", None)

    ui.page_header(
        "🧭",
        "Skill Gap Intelligence",
        "See which required skills you already have, which to develop, and a "
        "prioritised learning plan for your target job.",
        eyebrow="AI Analysis",
    )

    profile = ui.require_ready_profile("compare your skills with a job")

    if profile is None:
        return

    education = primary_education(profile)

    col1, col2, col3 = st.columns(3)
    with col1:
        ui.stat_card("Candidate", profile.get("full_name", "—"), profile.get("experience_level", ""))
    with col2:
        ui.stat_card("Target role", profile.get("target_role", "—"), profile.get("target_company", ""))
    with col3:
        ui.stat_card("Education", education.get("degree") or "—", education.get("institution", ""))

    st.write("")

    job_description = st.text_area(
        "Target job description",
        value=profile.get("job_description", ""),
        height=170,
        placeholder="Paste the complete job description here...",
        key="skills_jd",
        max_chars=15000,
    )

    has_result = bool(st.session_state.get("skill_analysis"))

    if st.button("🔄  Analyse again" if has_result else "🚀  Analyse my skills", type="primary", use_container_width=True):

        if not job_description.strip():
            st.error("Please paste a job description.")
        else:
            try:
                with st.spinner("Gemini is comparing your skills with the job..."):
                    st.session_state["skill_analysis"] = generate_skill_suggestions(
                        profile=profile, job_description=job_description,
                    )
            except Exception as error:
                log_error("Skill analysis failed", error)
                st.error(friendly_error_message(error))

    result = st.session_state.get("skill_analysis")

    if result:
        _results(result, profile)
    else:
        st.write("")
        ui.empty_state("🧭", "No analysis yet", "Paste a job description and click Analyse to see your skill gaps and learning plan.")
