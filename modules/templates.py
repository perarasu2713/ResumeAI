"""
Templates page: see your own resume in every design, pick one,
and download it.

The gallery renders live thumbnails of the user's actual resume
(not stock images), the approach used by leading resume builders
so users can compare designs with their real content.
"""

import streamlit as st

from components import ui
from components.template_preview import (
    render_template_preview,
    render_template_thumbnail,
)
from services.ai_errors import friendly_error_message, log_error
from services.docx_export import build_resume_docx, build_resume_text
from services.export_utils import safe_filename
from services.pdf_export import build_resume_pdf
from services.resume_document import build_resume_document
from services.resume_service import generate_resume
from services.template_registry import DEFAULT_TEMPLATE, TEMPLATE_CATEGORIES, TEMPLATES


@st.cache_data(show_spinner=False, max_entries=40)
def resume_pdf_bytes(resume_markdown, template_name, accent=None):
    """Cached so switching pages does not rebuild the same PDF."""

    return build_resume_pdf(build_resume_document(resume_markdown), template_name, accent=accent)


@st.cache_data(show_spinner=False, max_entries=40)
def resume_docx_bytes(resume_markdown, template_name, accent=None):
    return build_resume_docx(build_resume_document(resume_markdown), template_name, accent=accent)


def resume_downloads(resume, document, template_name, accent, key_prefix):
    """PDF, Word and plain-text download buttons for the resume."""

    base = [document["name"], "Resume", template_name]

    try:
        st.download_button(
            "Download PDF", data=resume_pdf_bytes(resume, template_name, accent),
            file_name=safe_filename(*base, extension="pdf"), mime="application/pdf",
            type="primary", icon="⬇️", use_container_width=True, key=f"{key_prefix}_pdf",
        )
    except Exception as error:
        log_error("Resume PDF export failed", error)
        st.error("The PDF could not be created. Please try another template or regenerate the resume.")

    try:
        st.download_button(
            "Download Word (.docx)", data=resume_docx_bytes(resume, template_name, accent),
            file_name=safe_filename(*base, extension="docx"),
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            icon="📄", use_container_width=True, key=f"{key_prefix}_docx",
        )
    except Exception as error:
        log_error("Resume Word export failed", error)
        st.error("The Word file could not be created.")

    st.download_button(
        "Download plain text (.txt)", data=build_resume_text(document),
        file_name=safe_filename(document["name"], "Resume", extension="txt"), mime="text/plain",
        icon="📝", use_container_width=True, key=f"{key_prefix}_txt",
        help="For pasting into online application forms.",
    )


def _select(name):
    st.session_state["selected_template"] = name


def _go(page):
    st.session_state.nav_page = page


def _generate_now(profile):

    try:
        with st.spinner("Gemini is writing your resume from your profile..."):
            st.session_state["generated_resume"] = generate_resume(profile)
            st.session_state["resume_generated"] = True
        st.rerun()

    except Exception as error:
        log_error("Resume generation from Templates failed", error)
        st.error(friendly_error_message(error))


def _ats_tone(rating):
    return "success" if rating == "Excellent" else "primary"


def render_templates():

    st.session_state.setdefault("selected_template", DEFAULT_TEMPLATE)

    ui.page_header(
        "🎨",
        "Resume Templates",
        "See your own resume in every design. Pick one and download a "
        "print-ready PDF. Your content stays identical across templates.",
        eyebrow="Step 3 of 4",
    )

    resume = str(st.session_state.get("generated_resume") or "")

    if not resume.strip():
        profile = ui.require_ready_profile("generate your resume")

        if profile is None:
            return

        ui.empty_state(
            "📄",
            "No resume generated yet",
            "Generate your resume once. Every template below will then show your real content.",
        )
        st.write("")

        if st.button("✨  Generate my resume now", type="primary"):
            _generate_now(profile)

        return

    try:
        document = build_resume_document(resume)

    except ValueError as error:
        st.error(
            f"This resume could not be laid out ({error}). Regenerate it, "
            "or fix the text in Resume Builder → Edit text."
        )
        return

    selected = st.session_state["selected_template"]

    if selected not in TEMPLATES:
        selected = DEFAULT_TEMPLATE
        st.session_state["selected_template"] = selected

    # ---------------- Gallery ----------------

    ui.section_title("Choose a design", f"{len(TEMPLATES)} professional templates · live with your content")

    accent = ui.color_picker()

    # Category filter, as in the template galleries of Resume Now and Zety.
    counts = {category: sum(1 for t in TEMPLATES.values() if t.get("category") == category) for category in TEMPLATE_CATEGORIES}
    options = [f"All ({len(TEMPLATES)})"] + [f"{category} ({counts[category]})" for category in TEMPLATE_CATEGORIES if counts[category]]
    choice = st.pills("Style", options, default=options[0], key="tpl_category") or options[0]
    category = None if choice.startswith("All") else choice.split(" (")[0]

    names = [name for name, template in TEMPLATES.items() if category is None or template.get("category") == category]

    for row_start in range(0, len(names), 3):
        columns = st.columns(3, gap="medium")

        for column, name in zip(columns, names[row_start:row_start + 3]):
            template = TEMPLATES[name]

            with column:
                render_template_thumbnail(document, name, accent)

                st.html(
                    f"""
                    <div style="margin-top:10px; display:flex; justify-content:space-between; align-items:center; gap:8px;">
                        <span style="font-weight:700; font-size:15.5px; color:#101828;">{ui.clean(name)}</span>
                        <span style="display:flex; gap:4px;">{ui.pill(template.get("category", ""), "neutral")}{ui.pill(f"ATS: {template['ats']}", _ats_tone(template['ats']))}</span>
                    </div>
                    <div style="font-size:12.5px; line-height:18px; color:#5d6b82; margin:4px 0 8px; height:36px; overflow:hidden;">{ui.clean(template['best_for'])}</div>
                    """
                )

                if name == selected:
                    st.button("✓ Selected", key=f"tpl_{name}", disabled=True, use_container_width=True)
                else:
                    st.button("Use this template", key=f"tpl_{name}", use_container_width=True,
                              on_click=_select, args=(name,))

        st.write("")

    # ---------------- Preview and download ----------------

    template = TEMPLATES[selected]

    ui.section_title(f"{selected} template", template["description"])

    left, right = st.columns([1.7, 1], gap="large")

    with left:
        render_template_preview(document, selected, height=1000, accent=accent)

    with right:
        ui.sticky_marker()

        st.html(
            f"""
            <div class="rai-card">
                <div class="rai-stat-label">Selected template</div>
                <div class="rai-stat-value">{ui.clean(selected)}</div>
                <div style="display:flex; gap:6px; flex-wrap:wrap; margin:6px 0 10px;">
                    {ui.pill(f"ATS: {template['ats']}", _ats_tone(template['ats']))}
                    {ui.pill("One column" if template['layout'] == 'single' else "Two columns", "neutral")}
                    {ui.pill("Serif" if template['font'] == 'serif' else "Sans-serif", "neutral")}
                </div>
                <div class="rai-card-text">{ui.clean(template['best_for'])}</div>
            </div>
            """
        )

        st.write("")

        resume_downloads(resume, document, selected, accent, "tpl")

        st.button("Edit resume text", icon="✏️", use_container_width=True,
                  on_click=_go, args=("Resume Builder",))

        st.button("Write a matching cover letter", icon="✉️", use_container_width=True,
                  on_click=_go, args=("Cover Letter",))

        if template["layout"] == "sidebar":
            ui.notice("ℹ️", "Two-column designs look great to people. For online applications that go through an ATS, the one-column templates are the safest choice.")
