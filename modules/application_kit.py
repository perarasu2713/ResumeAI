"""
Apply-Ready Kit page (no AI).

A pre-submit checklist with a readiness score (Zety's "Resume Check")
and one-click download of every document for the application in a
single ZIP (the "Download & Send" step of Zety and Resume Now).
"""

from datetime import date
from html import escape

import streamlit as st

from components import ui
from services.application_kit import (
    FAIL,
    PASS,
    WARN,
    build_application_zip,
    kit_filename,
    readiness_checks,
    readiness_score,
    resume_pages,
)
from services.job_tracker import move_to_stage, new_job
from services.template_registry import TEMPLATES


STATUS = {
    PASS: ("✓", "#0b7d71", "#e7f7f5", "Passed"),
    WARN: ("!", "#9a5b00", "#fff6e5", "Improve"),
    FAIL: ("✕", "#b42318", "#fef3f2", "Fix"),
}


@st.cache_data(show_spinner=False, max_entries=8)
def _pages(resume, template, accent):
    return resume_pages(resume, template, accent)


def _go(page):
    st.session_state.nav_page = page


def _log_application(profile):
    """Add or move the target job to Applied in the Job Tracker."""

    company = (profile.get("target_company") or "").strip()
    title = (profile.get("target_role") or "").strip()
    jobs = list(st.session_state.get("tracked_jobs", []))

    for index, job in enumerate(jobs):
        if job["company"].lower() == company.lower() and job["title"].lower() == title.lower():
            jobs[index] = move_to_stage(job, "Applied")
            break
    else:
        jobs.append(move_to_stage(new_job(company=company, title=title, job_description=profile.get("job_description", "")), "Applied"))

    st.session_state["tracked_jobs"] = jobs
    st.session_state["kit_flash"] = f"Logged in Job Tracker: {title} at {company} is now Applied, with a follow-up reminder in 7 days."


def _score_card(score, checks):

    tone = ui.score_tone(score)
    ring = {"good": "var(--success)", "fair": "#f59e0b", "low": "#ef4444"}[tone]
    counts = {status: sum(1 for c in checks if c["status"] == status) for status in (PASS, WARN, FAIL)}
    verdict = {"good": "Ready to apply", "fair": "Almost ready", "low": "Not ready yet"}[tone]

    st.html(
        f"""
        <div class="rai-card">
            <div class="rai-score">
                <div class="rai-ring" style="--value:{score}; --ring:{ring};"><div>{score}%</div></div>
                <div>
                    <div class="rai-score-title">{verdict}</div>
                    <div class="rai-score-label">Readiness for this application</div>
                </div>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap; margin-top:14px;">
                {ui.pill(f"{counts[PASS]} passed", "success")}
                {ui.pill(f"{counts[WARN]} to improve", "warning")}
                {ui.pill(f"{counts[FAIL]} to fix", "neutral")}
            </div>
        </div>
        """
    )


def _checklist(checks):

    order = {FAIL: 0, WARN: 1, PASS: 2}

    for check in sorted(checks, key=lambda c: order[c["status"]]):
        icon, colour, background, label = STATUS[check["status"]]

        col1, col2 = st.columns([5, 1.1], vertical_alignment="center")
        with col1:
            st.html(
                '<div class="rai-card" style="padding:12px 16px; display:flex; gap:14px; align-items:flex-start;">'
                f'<div style="flex-shrink:0; width:28px; height:28px; border-radius:50%; display:grid; place-items:center; '
                f'font-weight:800; color:{colour}; background:{background};">{icon}</div>'
                f'<div><div style="font-weight:600; color:#0f172a;">{escape(check["label"])}</div>'
                f'<div style="color:#5b6578; font-size:13px; margin-top:2px;">{escape(check["detail"])}</div></div></div>'
            )
        with col2:
            if check["status"] != PASS and check.get("fix_page"):
                st.button(label, key=f"kit_fix_{check['id']}", use_container_width=True,
                          on_click=_go, args=(check["fix_page"],), help=f"Open {check['fix_page']}")


def _kit(profile, resume, letter, jd, checks):

    with st.container(border=True):
        st.markdown("**📦 Your application kit**")

        templates = list(TEMPLATES)
        current = st.session_state.get("selected_template", templates[0])
        template = st.selectbox("Template", templates, index=templates.index(current) if current in templates else 0, key="kit_template")
        accent = st.session_state.get("template_color")

        contents = []
        if resume.strip():
            contents += ["📄 Resume (PDF, Word, plain text)"]
        if letter.strip():
            contents += ["✉️ Cover letter (PDF, Word)"]
        if profile.get("full_name"):
            contents += ["🌐 Portfolio website (index.html)"]
        contents += ["✅ Application checklist"]

        st.html("".join(f'<div class="rai-tip"><span>{escape(item)}</span></div>' for item in contents))
        st.caption(f"Uses your chosen template and colour. Saved as {kit_filename(profile)}")

        if not resume.strip():
            st.button("Generate my resume first", key="kit_go_resume", type="primary", icon="📄",
                      use_container_width=True, on_click=_go, args=("Resume Builder",))
            return

        data, _ = build_application_zip(profile, resume, letter, template, accent, jd, checks)

        st.download_button(
            "Download application kit (.zip)",
            data=data,
            file_name=kit_filename(profile),
            mime="application/zip",
            type="primary",
            icon="📦",
            use_container_width=True,
            key="kit_download",
        )

        if profile.get("target_company") and profile.get("target_role"):
            st.button("I've applied: log it in Job Tracker", key="kit_log", icon="📋", use_container_width=True,
                      on_click=_log_application, args=(profile,))


def render_application_kit():

    ui.page_header(
        "🚀",
        "Apply-Ready Kit",
        "Check your application against a professional checklist, fix what is missing, "
        "then download every document for this job in one ZIP file.",
        eyebrow="Instant Tools",
    )

    flash = st.session_state.pop("kit_flash", None)
    if flash:
        st.success(flash)

    profile = st.session_state.get("user_profile") or {}
    resume = str(st.session_state.get("generated_resume") or "")
    letter = str(st.session_state.get("generated_cover_letter") or "")
    jd = profile.get("job_description", "")

    role = profile.get("target_role") or "your target role"
    company = profile.get("target_company") or "the company"
    st.html(
        f'<div style="margin:-6px 0 14px; color:#334155;">Applying for <b>{escape(role)}</b> at <b>{escape(company)}</b> · '
        f'{date.today():%d %b %Y}</div>'
    )

    template = st.session_state.get("kit_template") or st.session_state.get("selected_template") or list(TEMPLATES)[0]
    pages = _pages(resume, template, st.session_state.get("template_color")) if resume.strip() else None
    checks = readiness_checks(profile, resume, letter, jd, pages)
    score = readiness_score(checks)

    left, right = st.columns([1.9, 1], gap="large")

    with left:
        ui.section_title("Pre-submit checklist", "Fix red items first")
        _checklist(checks)

    with right:
        _score_card(score, checks)
        st.write("")
        _kit(profile, resume, letter, jd, checks)

    ui.notice("ℹ️", "Readiness and match scores are ResumeAI estimates, not official ATS results. "
                    "Always read your documents once more before sending.")
