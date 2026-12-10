"""
Resume Examples page (no AI).

A searchable gallery of job-specific example resumes and cover letters,
as on Zety and Resume Now, shown in any ResumeAI template and colour.
All candidates and figures are fictional.
"""

from html import escape

import streamlit as st

from components import ui
from components.template_preview import render_template_preview, render_template_thumbnail
from services.docx_export import build_resume_docx
from services.export_utils import safe_filename
from services.pdf_export import build_resume_pdf
from services.resume_document import build_resume_document
from services.resume_examples import COVER_LETTERS, example_by_id, find_examples, levels
from services.template_registry import COLOR_THEMES, TEMPLATES


@st.cache_data(show_spinner=False)
def _document(example_id):
    return build_resume_document(example_by_id(example_id)["resume"])


@st.cache_data(show_spinner=False)
def _pdf(example_id, template, accent):
    return build_resume_pdf(_document(example_id), template, accent=accent)


@st.cache_data(show_spinner=False)
def _docx(example_id, template, accent):
    return build_resume_docx(_document(example_id), template, accent=accent)


def _open(example_id):
    st.session_state["example_open"] = example_id


def _close():
    st.session_state.pop("example_open", None)


def _phrases_for(role):
    st.session_state["phrase_role"] = role
    st.session_state.pop("phrase_role_pick", None)
    st.session_state.pop("phrase_query", None)
    st.session_state.nav_page = "Phrase Library"


def _gallery():

    col1, col2 = st.columns([1.6, 1])
    with col1:
        query = st.text_input("Search by job title", key="examples_query", placeholder="e.g. developer, analyst, marketing")
    with col2:
        level = st.selectbox("Experience level", ["All levels", *levels()], key="examples_level")

    examples = find_examples(query, None if level == "All levels" else level)

    if not examples:
        ui.empty_state("🔎", "No examples found", "Try a broader job title, such as “developer” or “analyst”.")
        return

    st.caption(f"{len(examples)} example{'s' if len(examples) != 1 else ''} · fictional candidates")

    for row in range(0, len(examples), 3):
        columns = st.columns(3)

        for column, example in zip(columns, examples[row:row + 3]):
            with column:
                with st.container(border=True):
                    render_template_thumbnail(_document(example["id"]), "Professional")
                    st.html(
                        f'<div style="margin-top:10px; display:flex; justify-content:space-between; align-items:center; gap:8px;">'
                        f'<b style="color:#0f172a; font-size:15px;">{escape(example["title"])}</b>'
                        f'{ui.pill(example["level"], "neutral")}</div>'
                    )
                    st.button("View example", key=f"example_view_{example['id']}", icon="👁️",
                              use_container_width=True, on_click=_open, args=(example["id"],))


def _viewer(example_id):

    example = example_by_id(example_id)

    if example is None:
        _close()
        return

    st.button("Back to all examples", key="example_back", icon="⬅️", on_click=_close)

    left, right = st.columns([2.1, 1], gap="large")

    with right:
        with st.container(border=True):
            st.html(
                f'<div class="rai-eyebrow">{escape(example["level"])} example</div>'
                f'<div style="font-size:21px; font-weight:700; color:#0f172a; margin:4px 0 2px;">{escape(example["title"])}</div>'
                '<div style="color:#5b6578; font-size:13px;">Fictional candidate · for inspiration only</div>'
            )

            template = st.selectbox("Template", list(TEMPLATES), key="example_template")
            colour = st.pills("Colour", ["Default", *COLOR_THEMES], default="Default", key="example_colour") or "Default"
            accent = COLOR_THEMES.get(colour)

            col1, col2 = st.columns(2)
            with col1:
                st.download_button("PDF", data=_pdf(example_id, template, accent), icon="⬇️", use_container_width=True,
                                   file_name=safe_filename("Example", example["title"], "Resume", extension="pdf"),
                                   mime="application/pdf", key="example_pdf")
            with col2:
                st.download_button("Word", data=_docx(example_id, template, accent), icon="📝", use_container_width=True,
                                   file_name=safe_filename("Example", example["title"], "Resume", extension="docx"),
                                   mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                   key="example_docx")

        with st.container(border=True):
            st.markdown("**Why this resume works**")
            for point in example["why"]:
                st.markdown(f"- {point}")

        st.button(f"Get {example['role']} phrases", key="example_phrases", type="primary", icon="📚",
                  use_container_width=True, on_click=_phrases_for, args=(example["role"],),
                  help="Open the Phrase Library for this role and add phrases to your own profile.")

    with left:
        render_template_preview(_document(example_id), template, accent=accent)


def _cover_letters():

    st.caption("Short, specific letters that open with value and end with a clear next step. All fictional.")

    for letter in COVER_LETTERS:
        with st.expander(f"✉️  {letter['title']}"):
            col1, col2 = st.columns([2.1, 1], gap="large")
            with col1:
                st.html(
                    '<div class="rai-paper" style="font-size:13.5px; line-height:1.7; white-space:pre-wrap; max-height:none;">'
                    + escape(letter["letter"]) + "</div>"
                )
            with col2:
                st.markdown("**Why it works**")
                for point in letter["why"]:
                    st.markdown(f"- {point}")
                st.button("Write my own letter", key=f"cl_go_{letter['id']}", icon="✍️", use_container_width=True,
                          on_click=lambda: st.session_state.update(nav_page="Cover Letter"))


def render_resume_examples():

    ui.page_header(
        "🗂️",
        "Resume Examples",
        "Real-world style resumes and cover letters for popular job titles. "
        "See each in any template, learn why it works, then build yours.",
        eyebrow="Instant Tools",
    )

    tab_resumes, tab_letters = st.tabs(["Resume examples", "Cover letter examples"])

    with tab_resumes:
        opened = st.session_state.get("example_open")
        if opened:
            _viewer(opened)
        else:
            _gallery()

    with tab_letters:
        _cover_letters()

    ui.notice("ℹ️", "Examples show structure and style. Never copy another person's achievements: "
                    "use the Phrase Library and your own facts instead.")
