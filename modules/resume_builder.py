"""
AI Resume Builder page.
"""

import streamlit as st

from components import ui
from services.ai_errors import friendly_error_message, log_error
from services.profile_service import calculate_profile_strength
from components.template_preview import render_template_preview
from services.resume_document import build_resume_document
from services.template_registry import DEFAULT_TEMPLATE, TEMPLATES
from services.resume_service import generate_resume, normalize_resume_markdown


def _generate(profile):
    """Generate a resume and store it in session state."""

    try:
        with st.spinner(
            "Gemini is analysing your profile and writing your resume..."
        ):
            st.session_state["generated_resume"] = generate_resume(profile)
            st.session_state["resume_generated"] = True

        st.success("Your resume has been generated.")

    except Exception as error:
        log_error("Resume generation failed", error)
        st.error(friendly_error_message(error))


def render_resume_builder():

    st.session_state.setdefault("resume_generated", False)
    st.session_state.setdefault("generated_resume", "")

    ui.page_header(
        "📄",
        "AI Resume Builder",
        "Generate an ATS-friendly resume from your profile, tailored to "
        "your target role. Only the information you provided is used.",
        eyebrow="AI Writing",
    )

    profile = ui.require_ready_profile("generate your resume")

    if profile is None:
        return

    strength = calculate_profile_strength(profile)

    col1, col2, col3 = st.columns(3)

    with col1:
        ui.stat_card("Candidate", profile.get("full_name", "—"), profile.get("email", ""))

    with col2:
        ui.stat_card("Target role", profile.get("target_role", "—"), profile.get("experience_level", ""))

    with col3:
        ui.stat_card("Profile strength", f"{strength['score']}%", "Completeness of your profile", strength["score"])

    if strength["missing"]:
        st.caption(
            "Tip: adding " + ", ".join(strength["missing"][:3])
            + " will make your resume stronger."
        )

    if profile.get("job_description"):
        ui.notice("🎯", "Target job description detected. The resume will emphasise matching skills you already have.")
    else:
        ui.notice("💡", "No job description provided. The resume will be tailored to your target role. Add a job description in your profile for better targeting.")

    st.write("")

    has_resume = bool(st.session_state.get("generated_resume", "").strip())

    if st.button(
        "🔄  Regenerate resume" if has_resume else "✨  Generate my AI resume",
        type="primary",
        use_container_width=True,
    ):
        _generate(profile)

    resume_content = st.session_state.get("generated_resume", "")

    if not resume_content.strip():
        return

    ui.section_title("Your resume", "Review every line for accuracy before sending")

    flash = st.session_state.pop("resume_flash", None)

    if flash:
        st.success(flash)

    preview_tab, edit_tab = st.tabs(["Preview", "Edit text"])

    with preview_tab:
        _render_preview(resume_content)

    with edit_tab:
        _render_editor(resume_content)

    col1, col2 = st.columns(2)

    with col1:
        st.button(
            "Download PDF / Word",
            type="primary",
            icon="🎨",
            use_container_width=True,
            on_click=_go_to_templates,
        )

    with col2:
        st.download_button(
            label="Download text (Markdown)",
            data=resume_content,
            file_name="ResumeAI_Resume.md",
            mime="text/markdown",
            icon="📝",
            use_container_width=True,
        )


def _render_preview(resume_content):
    """
    Show the resume exactly as it will be downloaded, in the chosen
    template and colour (not as raw Markdown).
    """

    try:
        document = build_resume_document(resume_content)
    except ValueError:
        with st.container(border=True):
            st.markdown(resume_content)
        return

    names = list(TEMPLATES)
    current = st.session_state.get("selected_template", DEFAULT_TEMPLATE)

    col1, col2 = st.columns([1, 2])

    with col1:
        choice = st.selectbox(
            "Template",
            names,
            index=names.index(current) if current in names else 0,
            key="builder_template",
        )
        st.session_state["selected_template"] = choice

    with col2:
        accent = ui.color_picker(key="builder_color")

    render_template_preview(document, choice, height=1100, accent=accent)


def _go_to_templates():
    st.session_state.nav_page = "Templates"


def _render_editor(resume_content):
    """
    Let users correct the AI output directly. Changes are validated
    with the same parser the templates use, so a saved edit always
    renders in every template.
    """

    st.caption(
        "Edit the text directly. Keep the structure: the first line is "
        "'# Your Name', sections start with '## ', bullets start with '- ' "
        "and entry titles are written as **Title** | Company | Dates."
    )

    if st.session_state.get("resume_editor_source") != resume_content:
        st.session_state["resume_editor"] = resume_content
        st.session_state["resume_editor_source"] = resume_content

    edited = st.text_area(
        "Resume text",
        key="resume_editor",
        height=520,
        label_visibility="collapsed",
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Save changes", type="primary", icon="💾", use_container_width=True, key="resume_save_edit"):
            try:
                cleaned = normalize_resume_markdown(edited)
                build_resume_document(cleaned)
            except ValueError as error:
                st.error(f"Could not save: {error} Check the structure described above.")
            else:
                st.session_state["generated_resume"] = cleaned
                # The editor reloads the cleaned text on the next run;
                # a widget's value cannot be changed after it is drawn.
                st.session_state["resume_editor_source"] = None
                st.session_state["resume_flash"] = "Changes saved. Every template now uses your edited text."
                st.rerun()

    with col2:
        if st.button("Discard changes", use_container_width=True, key="resume_discard_edit"):
            st.session_state["resume_editor_source"] = None
            st.rerun()
