"""
ResumeAI Dashboard: the command centre of the application.

Shows live progress from session state, the recommended
workflow, and entry points to every tool.
"""

import streamlit as st

from components import ui
from services.template_registry import COLOR_THEMES, TEMPLATES
from services.profile_service import (
    calculate_profile_strength,
    get_workspace_status,
)


# (icon, title, description, page, button text, tag)
TOOL_GROUPS = [
    ("Build", "Create your documents", "build", [
        ("👤", "Career Profile", "Enter or import your details once, with a live preview and strength score. Every tool reuses it.", "Personal Information", "Open profile", ""),
        ("📄", "AI Resume Builder", "Generate an ATS-friendly resume tailored to your target role, using only your real information.", "Resume Builder", "Build resume", "AI"),
        ("📚", "Phrase Library", "Ready-to-adapt summaries, bullet points and skills for 14 job titles. Add them in one click.", "Phrase Library", "Browse phrases", "Instant"),
        ("🗂️", "Resume Examples", "Job-specific example resumes and cover letters, shown in any template and colour.", "Resume Examples", "See examples", "Instant"),
        ("✉️", "Cover Letter Studio", "Create a personalised cover letter for a specific company, role and job description.", "Cover Letter", "Write cover letter", "AI"),
        ("🎨", "Templates & Export", "Choose from 10 ATS-friendly templates and 7 colours, then download as PDF, Word or text.", "Templates", "Browse templates", ""),
        ("🕘", "Version History", "Save a tailored resume for each application, restore any version and compare changes.", "Version History", "Open versions", "Instant"),
    ]),
    ("Improve", "Make every application stronger", "improve", [
        ("🎯", "ATS & Recruiter Review", "Upload any resume to check keyword coverage and get feedback from an AI hiring panel.", "ATS Resume Analyzer", "Analyse resume", "AI"),
        ("✅", "Resume Checker", "Instant line-by-line feedback on every bullet: verbs, results, length and clichés.", "Resume Checker", "Check bullets", "Instant"),
        ("🧠", "Skill Gap Intelligence", "Compare your skills with a job description and get a prioritised learning roadmap.", "AI Skill Suggestions", "Analyse skills", "AI"),
        ("🧩", "Job Match", "See required and nice-to-have skills you have or miss for any job, in one second.", "Job Match", "Match a job", "Instant"),
    ]),
    ("Job search", "Land the interview and the offer", "search", [
        ("🚀", "Apply-Ready Kit", "Pre-submit checklist with a readiness score, then every document for the job in one ZIP.", "Apply-Ready Kit", "Get ready to apply", "Instant"),
        ("📋", "Job Tracker", "Track applications from saved to offer, with follow-ups, a calendar and CSV export.", "Job Tracker", "Open tracker", "Instant"),
        ("🎤", "Interview Coach", "Practise questions from your own resume and job, with STAR feedback and a stronger answer.", "Interview Coach", "Practise interview", "AI"),
        ("💬", "Career Messages", "LinkedIn headline, About section and job-search emails written from your profile.", "Career Messages", "Write messages", "AI"),
        ("🌐", "Portfolio Website", "Turn your profile into a personal website and publish it free on GitHub Pages.", "Portfolio Website", "Build website", "Instant"),
    ]),
]

TOOLS = [tool[:5] for _, _, _, tools in TOOL_GROUPS for tool in tools]


def _next_page(status):
    """Where the main call to action leads, based on progress."""

    if status["resume_ready"]:
        return "Templates"

    return "Resume Builder" if status["profile_saved"] else "Personal Information"


def _navigate(page):
    st.session_state.nav_page = page


def _start_import():
    st.session_state.nav_page = "Personal Information"
    st.session_state["pf_flash"] = "Click “Import from resume” below and upload your current resume."


def _hero_copy(name):

    greeting = f"Welcome back, {name}. " if name else ""

    st.html(
        f"""
        <div class="rai-hero-chip">✨ AI resume &amp; cover letter builder</div>
        <div class="rai-hero-title">Build a job-winning resume<br><span>in minutes, not hours.</span></div>
        <div class="rai-hero-text">
            {ui.clean(greeting)}Enter your details once. ResumeAI writes an ATS-friendly
            resume and a tailored cover letter, finds your skill gaps and reviews your
            resume like a recruiter, using only facts you provide.
        </div>
        <div class="rai-hero-ticks">
            <span><b>✓</b>ATS-friendly templates</span>
            <span><b>✓</b>PDF &amp; Word export</span>
            <span><b>✓</b>No invented content</span>
        </div>
        """
    )


def _hero_art(strength):

    st.html(
        f"""
        <div class="rai-docs" aria-hidden="true">
            <div class="rai-doc rai-doc-back">
                <div class="l h"></div><div class="l a"></div>
                <div class="l s"></div><div class="l w90"></div><div class="l w80"></div><div class="l w70"></div>
                <div class="l s"></div><div class="l w80"></div><div class="l w60"></div>
            </div>
            <div class="rai-doc rai-doc-front">
                <div class="l h"></div><div class="l a"></div><div class="l w60"></div>
                <div class="l s"></div><div class="l w90"></div><div class="l w80"></div><div class="l w90"></div>
                <div class="l s"></div><div class="l w80"></div><div class="l w70"></div><div class="l w90"></div>
                <div class="l s"></div><div class="l w60"></div><div class="l w80"></div>
            </div>
            <div class="rai-badge rai-badge-score">
                <span class="dot">📈</span>
                <span>Profile strength {int(strength)}%<small>Live as you type</small></span>
            </div>
            <div class="rai-badge rai-badge-ai">
                <span class="dot p">✨</span>
                <span>Gemini AI<small>Writes from your facts</small></span>
            </div>
        </div>
        """
    )


def _hero_stats():

    tools = sum(len(tools) for _, _, _, tools in TOOL_GROUPS)
    templates = len(TEMPLATES)
    themes = len(COLOR_THEMES)

    st.html(
        f"""
        <div class="rai-hero-stats">
            <div><b>{tools}</b><span>career tools in one workspace</span></div>
            <div><b>{templates} × {themes}</b><span>templates × colour themes</span></div>
            <div><b>PDF · Word</b><span>plus plain text for job portals</span></div>
            <div><b>100%</b><span>your own facts, never invented</span></div>
        </div>
        """
    )


def _render_stats(status, profile_started):

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        strength = status["profile_strength"]
        ui.stat_card(
            "Profile strength",
            f"{strength}%" if profile_started else "—",
            "Ready for AI tools" if status["profile_saved"] else ("Required fields missing" if profile_started else "Profile not started"),
            strength,
        )

    with col2:
        ui.stat_card(
            "Resume",
            "Ready" if status["resume_ready"] else "Not created",
            "Ready to download" if status["resume_ready"] else "Generate from your profile",
        )

    with col3:
        ui.stat_card(
            "Cover letter",
            "Ready" if status["cover_letter_ready"] else "Not created",
            "Ready to download" if status["cover_letter_ready"] else "Tailor one to a job",
        )

    with col4:
        match = status["ats_coverage"]
        label = "Resume score (ATS review)"

        if match is None:
            match = status["skill_match"]
            label = "Skill match"

        ui.stat_card(
            label,
            f"{float(match):.0f}%" if match is not None else "—",
            "Latest analysis result" if match is not None else "Run an analysis to see this",
            match,
        )


def _render_workflow(status):

    steps = [
        ("01", "Build profile", status["profile_saved"]),
        ("02", "Generate resume", status["resume_ready"]),
        ("03", "Tailor cover letter", status["cover_letter_ready"]),
        ("04", "Analyse & improve", status["ats_coverage"] is not None or status["skill_match"] is not None),
    ]

    current_found = False
    cards = []

    for number, title, done in steps:

        if done:
            css, state = "rai-step rai-step-done", "✓ Completed"

        elif not current_found:
            css, state = "rai-step rai-step-current", "→ Up next"
            current_found = True

        else:
            css, state = "rai-step", "Waiting"

        cards.append(
            f"""
            <div class="{css}">
                <div class="rai-step-number">{"✓" if done else int(number)}</div>
                <div class="rai-step-title">{title}</div>
                <div class="rai-step-state">{state}</div>
            </div>
            """
        )

    st.html(f'<div class="rai-steps">{"".join(cards)}</div>')


TAGS = {"AI": "rai-tag rai-tag-ai", "Instant": "rai-tag rai-tag-instant"}


def _render_tools():

    index = 0

    for group, subtitle, tone, tools in TOOL_GROUPS:

        ui.section_title(group, subtitle)

        per_row = 4  # the same grid in every section, so cards line up down the page

        for row_start in range(0, len(tools), per_row):

            columns = st.columns(per_row)

            for column, (icon, title, text, page, action, tag) in zip(columns, tools[row_start:row_start + per_row]):

                with column:
                    with st.container(key=f"tool_card_{index}"):
                        badge = f'<span class="{TAGS[tag]}">{ui.clean(tag)}</span>' if tag else ""
                        st.html(
                            f"""
                            <div class="rai-tone-{tone}">
                                <div class="rai-card-icon">{ui.clean(icon)}</div>
                                <div class="rai-card-title">{ui.clean(title)}{badge}</div>
                                <div class="rai-card-text">{ui.clean(text)}</div>
                            </div>
                            """
                        )

                        st.button(
                            f"{action}  →",
                            key=f"dashboard_go_{page}",
                            use_container_width=True,
                            on_click=_navigate,
                            args=(page,),
                        )

                index += 1


def _render_cta(status):

    with st.container(key="cta_band"):
        text, action = st.columns([2.2, 1], gap="large", vertical_alignment="center")

        with text:
            st.html(
                """
                <div class="rai-cta-title">Your next interview starts with a great resume.</div>
                <div class="rai-cta-text">Build it from your real experience, tailor it to the job and
                download it as PDF or Word in a few minutes.</div>
                """
            )

        with action:
            st.button(
                "🚀  Build my resume" if not status["resume_ready"] else "🎨  Download resume",
                key="cta_start",
                use_container_width=True,
                on_click=_navigate,
                args=(_next_page(status),),
            )


def render_dashboard():

    profile = st.session_state.get("user_profile") or {}
    status = get_workspace_status(st.session_state)

    first_name = (profile.get("full_name") or "").split(" ")[0]

    with st.container(key="hero_band"):
        copy, art = st.columns([1.55, 1], gap="large")

        with copy:
            _hero_copy(first_name)

            with st.container(horizontal=True, gap="small", key="hero_actions"):
                st.button(
                    "🚀  Build my resume" if not status["resume_ready"] else "🎨  Download resume",
                    key="hero_start",
                    type="primary",
                    width="content",
                    on_click=_navigate,
                    args=(_next_page(status),),
                )

                st.button(
                    "📥  Import resume",
                    key="hero_import",
                    width="content",
                    on_click=_start_import,
                    help="Upload your current PDF or Word resume and we fill in your profile.",
                )

                st.button(
                    "🎯  Check resume",
                    key="hero_ats",
                    width="content",
                    on_click=_navigate,
                    args=("ATS Resume Analyzer",),
                )

        with art:
            _hero_art(status["profile_strength"])

        _hero_stats()

    ui.section_title("Overview", "Live status of your workspace")
    _render_stats(status, bool(profile.get("full_name")))

    if profile.get("full_name"):
        tips = calculate_profile_strength(profile)["tips"][:3]

        if tips:
            st.caption("Quick wins: " + " · ".join(f"{t['text']} (+{t['gain']}%)" for t in tips))

    ui.section_title("Your workflow", "Follow the steps for the best results")
    _render_workflow(status)

    _render_tools()

    _render_cta(status)

    st.write("")
    ui.notice("🔒", ui.privacy_text())
