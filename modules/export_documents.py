"""
Export centre: every document from this session in one place.
"""

import json

import streamlit as st

from components import ui
from modules.templates import resume_downloads
from services.docx_export import build_cover_letter_docx
from services.report_export import build_ats_report_pdf, build_skill_report_pdf
from services.ai_errors import log_error
from services.export_utils import safe_filename
from services.pdf_export import build_cover_letter_pdf
from services.resume_document import build_resume_document
from services.template_registry import DEFAULT_TEMPLATE, TEMPLATES


@st.cache_data(show_spinner=False, max_entries=20)
def cover_letter_pdf_bytes(text, name, template_name, accent):
    return build_cover_letter_pdf(text, template_name, name, accent)


@st.cache_data(show_spinner=False, max_entries=20)
def cover_letter_docx_bytes(text, name, template_name, accent):
    return build_cover_letter_docx(text, template_name, name, accent)


def _card(icon, title, text, ready):

    st.html(
        f"""
        <div class="rai-card" style="min-height:120px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div class="rai-card-icon" style="margin-bottom:8px;">{icon}</div>
                {ui.pill("Ready" if ready else "Not created", "success" if ready else "neutral")}
            </div>
            <div class="rai-card-title">{ui.clean(title)}</div>
            <div class="rai-card-text">{ui.clean(text)}</div>
        </div>
        """
    )


def render_export_documents():

    ui.page_header(
        "⬇️",
        "Export Documents",
        "Download everything you created in this session. Nothing is stored "
        "on a server, so download your files before closing the browser.",
        eyebrow="Step 4 of 4",
    )

    profile = st.session_state.get("user_profile") or {}
    name = profile.get("full_name") or "ResumeAI"

    resume = str(st.session_state.get("generated_resume") or "")
    letter = str(st.session_state.get("generated_cover_letter") or "")
    skills = st.session_state.get("skill_analysis")
    ats = st.session_state.get("ats_analysis")

    col1, col2 = st.columns(2, gap="large")

    # ---------------- Resume ----------------
    with col1:
        _card("📄", "Resume", "PDF, editable Word, or plain text for online forms.", bool(resume.strip()))
        st.write("")

        if resume.strip():
            names = list(TEMPLATES)
            current = st.session_state.get("selected_template", DEFAULT_TEMPLATE)

            choice = st.selectbox(
                "Template", names,
                index=names.index(current) if current in names else 0,
                key="export_template",
            )
            st.session_state["selected_template"] = choice

            accent = ui.color_picker(key="export_color")

            try:
                document = build_resume_document(resume)
            except ValueError:
                st.error("The resume could not be laid out. Please regenerate or edit it.")
            else:
                resume_downloads(resume, document, choice, accent, "exp")
        else:
            st.caption("Generate a resume in Resume Builder first.")

    # ---------------- Cover letter ----------------
    with col2:
        _card("✉️", "Cover letter", "Matches your resume design. PDF, Word or text.", bool(letter.strip()))
        st.write("")

        if letter.strip():
            company = st.session_state.get("cover_letter_company", "")
            template_name = st.session_state.get("selected_template", DEFAULT_TEMPLATE)
            accent = st.session_state.get("template_color")
            base = [name, "Cover_Letter", company]

            try:
                st.download_button(
                    "Download PDF", data=cover_letter_pdf_bytes(letter, name, template_name, accent),
                    file_name=safe_filename(*base, extension="pdf", max_length=50),
                    mime="application/pdf", type="primary", icon="⬇️", use_container_width=True, key="exp_cl_pdf",
                )
                st.download_button(
                    "Download Word (.docx)", data=cover_letter_docx_bytes(letter, name, template_name, accent),
                    file_name=safe_filename(*base, extension="docx", max_length=50),
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    icon="📄", use_container_width=True, key="exp_cl_docx",
                )
            except Exception as error:
                log_error("Cover letter export failed", error)
                st.error("The cover letter could not be exported.")

            st.download_button(
                "Download plain text (.txt)", data=letter.replace("**", ""),
                file_name=safe_filename(*base, extension="txt", max_length=50),
                mime="text/plain", icon="📝", use_container_width=True, key="exp_cl_txt",
            )
        else:
            st.caption("Generate a cover letter in Cover Letter first.")

    st.write("")
    col3, col4 = st.columns(2, gap="large")

    with col3:
        _card("🧭", "Skill gap analysis", "Matched and missing skills with your learning roadmap.", bool(skills))
        st.write("")
        if skills:
            try:
                st.download_button(
                    "Download PDF report", data=build_skill_report_pdf(skills, name, profile.get("target_role", "")),
                    file_name=safe_filename(name, "Skill_Gap_Report", extension="pdf"),
                    mime="application/pdf", type="primary", icon="⬇️", use_container_width=True, key="exp_sk_pdf",
                )
            except Exception as error:
                log_error("Skill report export failed", error)
                st.error("The skill report could not be created.")
            st.download_button(
                "Download data (JSON)", data=json.dumps(skills, indent=2, ensure_ascii=False),
                file_name=safe_filename(name, "Skill_Analysis", extension="json"),
                mime="application/json", use_container_width=True, key="exp_sk_json",
            )

    with col4:
        _card("🎯", "ATS & HR review", "Score, rule-based checks, hiring-panel feedback and rewrites.", bool(ats))
        st.write("")
        if ats and "checks" in ats:
            try:
                st.download_button(
                    "Download PDF report", data=build_ats_report_pdf(ats, name, st.session_state.get("ats_resume_name", "")),
                    file_name=safe_filename(name, "Resume_Review", extension="pdf"),
                    mime="application/pdf", type="primary", icon="⬇️", use_container_width=True, key="exp_ats_pdf",
                )
            except Exception as error:
                log_error("ATS report export failed", error)
                st.error("The review report could not be created.")
        if ats:
            st.download_button(
                "Download report (JSON)", data=json.dumps(ats, indent=2, ensure_ascii=False),
                file_name=safe_filename(name, "ATS_Report", extension="json"),
                mime="application/json", use_container_width=True,
            )

    st.write("")
    ui.notice("ℹ️", "Nothing is stored on a server. Download your documents, and save your profile file from Career Profile, before closing the browser.")
