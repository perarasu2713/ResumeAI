"""
ResumeAI: AI-powered resume and cover letter generator.

Entry point. Run with:
    streamlit run app.py --server.port 8502
"""

import logging

import streamlit as st

from components.custom_styles import apply_custom_styles
from components.sidebar import render_sidebar, PAGE_ICONS
from components import ui
from config.settings import validate_settings

from modules.dashboard import render_dashboard
from modules.user_input import render_personal_information
from modules.resume_builder import render_resume_builder
from modules.cover_letter import render_cover_letter
from modules.skill_suggestions import render_skill_suggestions
from modules.ats_analyzer import render_ats_analyzer
from modules.templates import render_templates
from modules.export_documents import render_export_documents
from modules.interview_coach import render_interview_coach
from modules.job_tracker import render_job_tracker
from modules.career_messages import render_career_messages
from modules.resume_checker import render_resume_checker
from modules.job_match import render_job_match
from modules.version_history import render_version_history
from modules.portfolio_website import render_portfolio_website
from modules.phrase_library import render_phrase_library
from modules.resume_examples import render_resume_examples
from modules.application_kit import render_application_kit
from modules.login import require_login, log_out, delete_account
from services import gemini_service, workspace_service


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

# Google's SDK logs routine details at INFO; keep only its warnings.
logging.getLogger("google_genai").setLevel(logging.WARNING)
logging.getLogger("httpx2").setLevel(logging.WARNING)


st.set_page_config(
    page_title="ResumeAI | AI Resume & Cover Letter Builder",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="auto",  # expanded on desktop, collapsed on phones
)

apply_custom_styles()


def _backup_answer_used(label):
    """Say honestly when the optional backup AI wrote an answer."""

    st.session_state["ai_backup_uses"] = st.session_state.get("ai_backup_uses", 0) + 1
    st.toast(
        f"Gemini was busy or out of quota, so this answer was written by the backup AI "
        f"({label}). Please review it carefully.",
        icon="🔁",
    )


gemini_service.set_backup_notifier(_backup_answer_used)

# Only logged-in users get past this line; others see the login page.
current_user = require_login()


def _request(action):
    st.session_state["_account_action"] = action


account_action = st.session_state.pop("_account_action", None)
if account_action == "logout":
    log_out()
elif account_action == "delete":
    delete_account()

selected_page = render_sidebar(
    current_user,
    on_logout=lambda: _request("logout"),
    on_delete=lambda: _request("delete"),
)

login_flash = st.session_state.pop("login_flash", None)
if login_flash:
    st.toast(login_flash, icon="👋")


PAGE_RENDERERS = {
    "Dashboard": render_dashboard,
    "Personal Information": render_personal_information,
    "Resume Builder": render_resume_builder,
    "Cover Letter": render_cover_letter,
    "AI Skill Suggestions": render_skill_suggestions,
    "ATS Resume Analyzer": render_ats_analyzer,
    "Templates": render_templates,
    "Export Documents": render_export_documents,
    "Interview Coach": render_interview_coach,
    "Job Tracker": render_job_tracker,
    "Career Messages": render_career_messages,
    "Resume Checker": render_resume_checker,
    "Job Match": render_job_match,
    "Version History": render_version_history,
    "Portfolio Website": render_portfolio_website,
    "Phrase Library": render_phrase_library,
    "Resume Examples": render_resume_examples,
    "Apply-Ready Kit": render_application_kit,
}


def render_coming_soon(page):

    ui.page_header(
        PAGE_ICONS.get(page, "📌"),
        page,
        "This workspace is being upgraded and will be available "
        "in the next development milestone.",
    )

    ui.empty_state(
        "🛠️",
        "Coming in the next milestone",
        "Template selection and PDF/Word export are under development.",
    )


def configuration_warning():
    """Tell the operator clearly when the AI key is not configured."""

    try:
        validate_settings()
    except ValueError:
        st.warning(
            "AI features are not configured yet: the GEMINI_API_KEY setting is missing. "
            "Locally, add it to the .env file. On Streamlit Cloud, add it under "
            "App settings → Secrets. Profile editing, templates and downloads still work."
        )


def render_page(page):
    """
    Render a page inside a safety net: an unexpected error shows a
    friendly message instead of a technical traceback, and the rest
    of the app keeps working.
    """

    renderer = PAGE_RENDERERS.get(page)

    try:
        if renderer:
            renderer()
        else:
            render_coming_soon(page)

    except Exception as error:
        # Streamlit uses exceptions to rerun and stop scripts; let them through.
        if type(error).__module__.startswith("streamlit"):
            raise

        logging.getLogger("resumeai").exception("Page '%s' failed", page)
        st.error(
            "Something went wrong on this page. Your profile and documents are safe. "
            "Try again, or open another page from the sidebar."
        )


if selected_page == "Account Settings":
    from modules.account_settings import render_account_settings

    render_account_settings(
        current_user,
        on_logout=lambda: _request("logout"),
        on_delete=lambda: _request("delete"),
    )
else:
    configuration_warning()
    render_page(selected_page)

# Save the user's work to their account whenever something changed.
workspace_service.save_if_changed(st.session_state, current_user)


st.html(
    """
    <div class="rai-footer">
        Built with Python, Streamlit and Google Gemini · ResumeAI © 2026<br>
        AI-generated content can contain mistakes. Review before sending.
    </div>
    """
)
