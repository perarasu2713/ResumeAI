"""
Career Messages.

Inspired by Jobscan's LinkedIn optimisation and Teal's email
templates: LinkedIn headline and About section, plus recruiter,
follow-up, thank-you, referral and internship emails, all written
from the user's own profile. Every text has a one-click copy button.
"""

from urllib.parse import quote

import streamlit as st

from components import ui
from prompts.career_messages_prompts import EMAIL_TYPES
from services.ai_errors import friendly_error_message, log_error
from services.career_messages_service import LINKEDIN_HEADLINE_LIMIT, generate_email, generate_linkedin
from services.export_utils import safe_filename


TONES = ["Professional", "Warm", "Confident", "Concise"]

EMAIL_HINTS = {
    "Recruiter outreach": "What should they know? e.g. saw the opening on LinkedIn, available from June.",
    "Application follow-up": "e.g. applied on 2 Dec through the careers page.",
    "Interview thank-you": "e.g. interviewer's name, a topic you discussed, the interview date.",
    "Referral request": "How you know them, e.g. fellow alumnus of my college, met at a hackathon.",
    "Internship enquiry": "e.g. looking for a 2-month summer internship in backend development.",
}


def mailto_link(subject, body, to=""):
    """A mailto: URL that opens the user's email app with the draft filled in."""

    return f"mailto:{quote(to)}?subject={quote(subject)}&body={quote(body)}"


def _apply_prefill():
    """Values sent from the Job Tracker (for example a follow-up email)."""

    prefill = st.session_state.pop("messages_prefill", None)

    if not prefill:
        return

    st.session_state["msg_type"] = prefill.get("email_type", "Recruiter outreach")
    st.session_state["msg_company"] = prefill.get("company", "")
    st.session_state["msg_role"] = prefill.get("role", "")
    st.session_state["messages_tab_hint"] = True


def _linkedin_tab(profile):

    st.caption("A headline and About section built from your profile. Edit them to sound like you before posting.")

    if st.button("Regenerate LinkedIn content" if st.session_state.get("linkedin_content") else "Generate LinkedIn content",
                 type="primary", icon="✨", key="li_generate"):
        try:
            with st.spinner("Writing your LinkedIn profile..."):
                st.session_state["linkedin_content"] = generate_linkedin(profile)
        except Exception as error:
            log_error("LinkedIn generation failed", error)
            st.error(friendly_error_message(error))

    content = st.session_state.get("linkedin_content")

    if not content:
        ui.empty_state("💼", "Stand out on LinkedIn", "Recruiters search LinkedIn by headline and skills. Generate options from your profile.")
        return

    ui.section_title("Headline options", f"LinkedIn limit: {LINKEDIN_HEADLINE_LIMIT} characters")

    for number, headline in enumerate(content["headlines"], start=1):
        st.caption(f"Option {number} · {len(headline)} characters")
        st.code(headline, language=None, wrap_lines=True)

    if content.get("about"):
        ui.section_title("About section", f"{len(content['about'].split())} words")
        st.code(content["about"], language=None, wrap_lines=True)

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**Skills to pin**")
        ui.chips(content.get("featured_skills"), "primary")

    with col2:
        st.markdown("**Tips for your profile**")
        for tip in content.get("tips") or []:
            st.markdown(f"- {tip}")

    text = "HEADLINE OPTIONS\n" + "\n".join(f"- {h}" for h in content["headlines"]) + "\n\nABOUT\n" + content.get("about", "")

    st.download_button("Download (TXT)", data=text, file_name=safe_filename(profile.get("full_name", ""), "LinkedIn", extension="txt"),
                       mime="text/plain", icon="⬇️", key="li_download")


def _email_tab(profile):

    if st.session_state.get("msg_type") not in EMAIL_TYPES:
        st.session_state["msg_type"] = "Recruiter outreach"

    with st.container(border=True):
        col1, col2 = st.columns([1.4, 1])
        with col1:
            email_type = st.selectbox("Email type", list(EMAIL_TYPES), key="msg_type")
        with col2:
            tone = st.segmented_control("Tone", TONES, default="Professional", key="msg_tone") or "Professional"

        st.caption(EMAIL_TYPES[email_type])

        col1, col2, col3 = st.columns(3)
        with col1:
            recipient = st.text_input("Recipient name", placeholder="Leave empty if unknown", key="msg_recipient")
        with col2:
            company = st.text_input("Company", value=profile.get("target_company", ""), key="msg_company")
        with col3:
            role = st.text_input("Role", value=profile.get("target_role", ""), key="msg_role")

        context = st.text_area("Extra details (optional)", placeholder=EMAIL_HINTS[email_type], height=80, max_chars=1500, key="msg_context")

        if st.button("Write email", type="primary", icon="✉️", key="msg_generate"):
            if not company.strip():
                st.error("Please enter the company.")
            else:
                details = {
                    "recipient_name": recipient, "company": company, "role": role,
                    "tone": tone, "extra_details": context,
                }
                try:
                    with st.spinner("Drafting your email..."):
                        st.session_state["career_email"] = dict(generate_email(profile, email_type, details), type=email_type)
                    st.session_state["msg_editor_source"] = None
                except Exception as error:
                    log_error("Email generation failed", error)
                    st.error(friendly_error_message(error))

    email = st.session_state.get("career_email")

    if not email:
        return

    ui.section_title(email["type"], "Edit, then copy or open in your email app")

    if st.session_state.get("msg_editor_source") != email:
        st.session_state["msg_subject_edit"] = email["subject"]
        st.session_state["msg_body_edit"] = email["body"]
        st.session_state["msg_editor_source"] = email

    subject = st.text_input("Subject", key="msg_subject_edit")
    body = st.text_area("Email", key="msg_body_edit", height=280)

    with st.expander("Copy text"):
        st.code(f"Subject: {subject}\n\n{body}", language=None, wrap_lines=True)

    col1, col2 = st.columns(2)
    with col1:
        st.link_button("Open in email app", mailto_link(subject, body), icon="📧", use_container_width=True)
    with col2:
        st.download_button("Download (TXT)", data=f"Subject: {subject}\n\n{body}",
                           file_name=safe_filename(email["type"], company, extension="txt"),
                           mime="text/plain", icon="⬇️", use_container_width=True, key="msg_download")


def render_career_messages():

    ui.page_header(
        "💬",
        "Career Messages",
        "LinkedIn headline and About section, plus recruiter, follow-up, thank-you "
        "and referral emails, written from your own profile.",
        eyebrow="AI Career Tools",
    )

    profile = ui.require_ready_profile("write LinkedIn content and emails")

    if profile is None:
        return

    _apply_prefill()

    if st.session_state.pop("messages_tab_hint", False):
        st.info("Follow-up email selected for you. Open the Emails tab and click Write email.")

    tab_email, tab_linkedin = st.tabs(["✉️ Emails", "💼 LinkedIn profile"])

    with tab_email:
        _email_tab(profile)

    with tab_linkedin:
        _linkedin_tab(profile)

    ui.notice("ℹ️", "Messages use only facts from your profile. Read every draft before sending.")
