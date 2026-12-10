"""
Cover Letter Studio.

Inspired by leading builders: the letter is generated from the
user's own profile, the design matches the resume template and
colour, and it can be edited and downloaded as PDF, Word or text.
Added controls: tone, length and which experiences to highlight.
"""

import re
from html import escape

import streamlit as st

from components import ui
from prompts.cover_letter_prompts import LENGTHS, TONES
from services.ai_errors import friendly_error_message, log_error
from services.cover_letter_service import generate_cover_letter
from services.docx_export import build_cover_letter_docx
from services.export_utils import safe_filename
from services.pdf_export import build_cover_letter_pdf
from services.profile_service import filled_entries
from services.resume_document import inline_to_markup
from services.template_registry import DEFAULT_TEMPLATE, resolve_template


TIPS = [
    "Address a named person when you know one; otherwise the letter uses “Hiring Manager”.",
    "Pick two or three highlights. A focused letter reads stronger than a list of everything.",
    "Paste the full job description so the letter mirrors the employer’s priorities.",
    "Always read the letter once and adjust anything that does not sound like you.",
]


def _highlight_options(profile):
    """Projects, experience and certifications the user can ask the AI to emphasise."""

    options = []

    for entry in filled_entries(profile, "experience"):
        if isinstance(entry, dict) and entry.get("title"):
            company = f" at {entry['company']}" if entry.get("company") else ""
            options.append(f"{entry.get('type', 'Experience')}: {entry['title']}{company}")

    for entry in filled_entries(profile, "projects"):
        if isinstance(entry, dict) and entry.get("name"):
            options.append(f"Project: {entry['name']}")

    for entry in filled_entries(profile, "certifications"):
        if isinstance(entry, dict) and entry.get("name"):
            options.append(f"Certification: {entry['name']}")

    for entry in filled_entries(profile, "achievements"):
        if isinstance(entry, dict) and entry.get("title"):
            options.append(f"Achievement: {entry['title']}")

    return options


def letter_html(text, template_name, accent, name):
    """Paper-style preview in the same font and colour as the resume."""

    template = resolve_template(template_name, accent)
    font = "Caladea, Cambria, Georgia, serif" if template["font"] == "serif" else "Carlito, Calibri, 'Segoe UI', Arial, sans-serif"

    blocks = [b for b in re.split(r"\n\s*\n", (text or "").strip()) if b.strip()]
    html = []

    for index, block in enumerate(blocks):
        lines = [re.sub(r"^#+\s*", "", line.strip()) for line in block.splitlines() if line.strip()]
        first = re.sub(r"[*_]", "", lines[0]).strip() if lines else ""

        if index == 0 and name and name.lower() in first.lower():
            details = "<br>".join(inline_to_markup(line) for line in lines[1:])
            html.append(
                f'<div style="font-size:24px; font-weight:700; color:{template["accent"]};">{escape(first)}</div>'
                f'<div style="font-size:12px; color:#4b5563; margin-top:4px;">{details}</div>'
                f'<div style="border-bottom:1.5px solid {template["accent"]}; margin:12px 0 18px;"></div>'
            )
        else:
            html.append(
                '<p style="margin:0 0 12px; font-size:13.5px; line-height:1.6; color:#1f2937;">'
                + "<br>".join(inline_to_markup(line) for line in lines)
                + "</p>"
            )

    return (
        f'<div class="rai-paper" style="font-family:{font}; padding:44px 52px; max-height:900px;">'
        + "".join(html) + "</div>"
    )


def _generate(profile, form):

    try:
        with st.spinner("Gemini is writing your cover letter..."):
            letter = generate_cover_letter(
                profile=profile,
                company_name=form["company"],
                job_title=form["job_title"],
                job_description=form["job_description"],
                hiring_manager=form["hiring_manager"],
                tone=form["tone"],
                length=form["length"],
                highlights=form["highlights"],
            )

        st.session_state["generated_cover_letter"] = letter
        st.session_state["cover_letter_generated"] = True
        st.session_state["cover_letter_company"] = form["company"]
        st.session_state["cover_editor_source"] = None
        st.session_state["cover_flash"] = "Your cover letter is ready. Review it below."
        st.rerun()

    except Exception as error:
        log_error("Cover letter generation failed", error)
        st.error(friendly_error_message(error))


def _form(profile):

    left, right = st.columns([1.6, 1], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("**Job details**")

            col1, col2 = st.columns(2)
            with col1:
                company = st.text_input("Company name *", value=profile.get("target_company", ""), placeholder="e.g. Infosys", key="cl_company")
            with col2:
                job_title = st.text_input("Job title *", value=profile.get("target_role", ""), placeholder="e.g. Software Engineer", key="cl_title")

            hiring_manager = st.text_input("Hiring manager (optional)", placeholder="e.g. Ms. Priya Raman", key="cl_manager")

            job_description = st.text_area(
                "Job description *", value=profile.get("job_description", ""), height=170,
                placeholder="Paste the complete job description here...", key="cl_jd", max_chars=15000,
            )

            st.markdown("**Style**")

            col1, col2 = st.columns(2)
            with col1:
                tone = st.segmented_control("Tone", list(TONES), default="Professional", key="cl_tone") or "Professional"
            with col2:
                length = st.segmented_control("Length", list(LENGTHS), default="Standard", key="cl_length") or "Standard"

            highlights = st.multiselect(
                "Highlight (optional)",
                _highlight_options(profile),
                max_selections=4,
                placeholder="Choose up to 4 items to emphasise",
                key="cl_highlights",
            )

    with right:
        ui.sticky_marker()
        st.html(
            '<div class="rai-card"><div class="rai-tips-title">Tips for a strong letter</div>'
            + "".join(f'<div class="rai-tip"><span>{escape(t)}</span></div>' for t in TIPS)
            + "</div>"
        )

    return {
        "company": company.strip(),
        "job_title": job_title.strip(),
        "hiring_manager": hiring_manager.strip(),
        "job_description": job_description.strip(),
        "tone": tone,
        "length": length,
        "highlights": highlights,
    }


def _editor(letter):

    if st.session_state.get("cover_editor_source") != letter:
        st.session_state["cover_editor"] = letter
        st.session_state["cover_editor_source"] = letter

    edited = st.text_area("Cover letter text", key="cover_editor", height=460, label_visibility="collapsed")

    if st.button("Save changes", type="primary", icon="💾", key="cover_save"):
        if not edited.strip():
            st.error("The cover letter cannot be empty.")
        else:
            st.session_state["generated_cover_letter"] = edited.strip()
            st.session_state["cover_editor_source"] = None
            st.session_state["cover_flash"] = "Changes saved."
            st.rerun()


def _downloads(letter, name, company, template_name, accent):

    base = [name, "Cover_Letter", company]

    col1, col2, col3 = st.columns(3)

    with col1:
        try:
            st.download_button(
                "Download PDF", data=build_cover_letter_pdf(letter, template_name, name, accent),
                file_name=safe_filename(*base, extension="pdf", max_length=50), mime="application/pdf",
                type="primary", icon="⬇️", use_container_width=True, key="cl_pdf",
            )
        except Exception as error:
            log_error("Cover letter PDF failed", error)
            st.error("The PDF could not be created.")

    with col2:
        try:
            st.download_button(
                "Download Word", data=build_cover_letter_docx(letter, template_name, name, accent),
                file_name=safe_filename(*base, extension="docx", max_length=50),
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                icon="📄", use_container_width=True, key="cl_docx",
            )
        except Exception as error:
            log_error("Cover letter Word failed", error)
            st.error("The Word file could not be created.")

    with col3:
        plain = re.sub(r"(\*\*|__)", "", letter)
        st.download_button(
            "Download text", data=plain, file_name=safe_filename(*base, extension="txt", max_length=50),
            mime="text/plain", icon="📝", use_container_width=True, key="cl_txt",
            help="For pasting into email or application forms.",
        )


def _clear():
    st.session_state["generated_cover_letter"] = ""
    st.session_state["cover_letter_generated"] = False


def render_cover_letter():

    st.session_state.setdefault("generated_cover_letter", "")
    st.session_state.setdefault("cover_letter_generated", False)

    ui.page_header(
        "✉️",
        "Cover Letter Studio",
        "Write a personalised cover letter from your profile. Choose the tone and "
        "length, pick what to highlight, and download it in your resume's design.",
        eyebrow="AI Writing",
    )

    profile = ui.require_ready_profile("write a tailored cover letter")

    if profile is None:
        return

    flash = st.session_state.pop("cover_flash", None)
    if flash:
        st.success(flash)

    form = _form(profile)
    letter = str(st.session_state.get("generated_cover_letter") or "")

    st.write("")

    if st.button(
        "🔄  Regenerate cover letter" if letter.strip() else "✨  Generate cover letter",
        type="primary", use_container_width=True, key="cl_generate",
    ):
        missing = [label for label, value in (("company name", form["company"]), ("job title", form["job_title"]), ("job description", form["job_description"])) if not value]

        if missing:
            st.error("Please add the " + ", ".join(missing) + ".")
        else:
            _generate(profile, form)

    if not letter.strip():
        return

    template_name = st.session_state.get("selected_template", DEFAULT_TEMPLATE)
    name = profile.get("full_name", "")
    company = st.session_state.get("cover_letter_company", form["company"])

    ui.section_title("Your cover letter", f"Design matches your resume: {template_name}")

    accent = ui.color_picker(key="cover_color")

    preview_tab, edit_tab = st.tabs(["Preview", "Edit text"])

    with preview_tab:
        st.html(letter_html(letter, template_name, accent, name))

    with edit_tab:
        _editor(letter)

    st.write("")
    _downloads(letter, name, company, template_name, accent)

    st.button("Clear cover letter", type="tertiary", icon="🗑️", on_click=_clear, key="cl_clear")
