"""
ATS & HR Review page.

Analyses either the resume built in ResumeAI or any uploaded PDF or
Word file, with rule-based checks, keyword coverage and an AI
hiring panel (ATS parser, recruiter, hiring manager).
"""

import json
from html import escape

import streamlit as st

from components import ui
from services.ai_errors import friendly_error_message, log_error
from services.ats_service import analyze_resume
from services.docx_export import build_resume_text
from services.export_utils import safe_filename
from services.keyword_highlight import highlight_html
from services.report_export import build_ats_report_pdf
from services.resume_document import build_resume_document
from services.resume_parser import extract_resume


STATUS_ICONS = {"pass": "✅", "warn": "⚠️", "fail": "❌"}
RATING_TONES = {"Strong": "success", "Good": "primary", "Needs work": "warning"}
SHORTLIST_TONES = {"Yes": "success", "Maybe": "warning", "No": "warning"}

SOURCE_BUILT = "My ResumeAI resume"
SOURCE_UPLOAD = "Upload a file"


# ---------------------------------------------------------------
# Input
# ---------------------------------------------------------------

def _resume_input():
    """Return (text, pages, source_name) or (None, None, None)."""

    built = str(st.session_state.get("generated_resume") or "").strip()

    options = [SOURCE_BUILT, SOURCE_UPLOAD] if built else [SOURCE_UPLOAD]

    source = st.segmented_control(
        "Resume to review", options, default=options[0], key="ats_source",
    ) or options[0]

    if source == SOURCE_BUILT and built:
        try:
            document = build_resume_document(built)
            st.caption("Reviewing the resume you generated in ResumeAI (as plain text, the way an ATS reads it).")
            return build_resume_text(document), None, "ResumeAI resume"
        except ValueError:
            st.warning("Your generated resume could not be read. Upload a file instead.")
            return None, None, None

    uploaded = st.file_uploader(
        "Upload your resume (PDF or Word, up to 10 MB)",
        key="ats_file",  # no type filter: phones often send files without a usable name or type
    )

    if uploaded is None:
        return None, None, None

    return uploaded, None, uploaded.name


def _run_analysis(resume_input, source_name, job_description):

    try:
        with st.spinner("Checking structure, keywords and asking the AI hiring panel..."):

            if isinstance(resume_input, str):
                text, pages = resume_input, None
            else:
                extracted = extract_resume(resume_input)
                text, pages = extracted["text"], extracted["pages"]

            analysis = analyze_resume(text, job_description, pages)

        st.session_state["ats_analysis"] = analysis
        st.session_state["ats_job_text"] = job_description
        st.session_state["ats_resume_name"] = source_name
        st.session_state["ats_flash"] = "Review complete."
        st.rerun()

    except Exception as error:
        log_error("ATS analysis failed", error)
        st.error(friendly_error_message(error))


# ---------------------------------------------------------------
# Result sections
# ---------------------------------------------------------------

def _score_header(analysis):

    overall = analysis.get("overall_score", 0)
    scores = analysis.get("category_scores", {})

    strength = {
        "score": overall,
        "categories": [{"name": name, "earned": value, "possible": 100} for name, value in scores.items()],
        "tips": [],
    }

    left, right = st.columns([1, 1.4], gap="large")

    with left:
        tone = {"good": "var(--success)", "fair": "#f59e0b", "low": "#ef4444"}[ui.score_tone(overall)]
        bars = "".join(
            f"""
            <div class="rai-cat-row"><span>{escape(c['name'])}</span><b>{c['earned']}%</b></div>
            <div class="rai-meter {ui.score_tone(c['earned'])}"><span style="width:{c['earned']}%"></span></div>
            """
            for c in strength["categories"]
        )
        facts = " · ".join(
            x for x in [
                f"{analysis['pages']} page{'s' if analysis['pages'] != 1 else ''}" if analysis.get("pages") else "",
                f"{analysis.get('word_count', 0)} words",
                f"{len(analysis.get('matched_keywords', []))}/{analysis.get('total_keywords', 0)} keywords",
            ] if x
        )
        st.html(
            f"""
            <div class="rai-card">
                <div class="rai-score">
                    <div class="rai-ring" style="--value:{overall}; --ring:{tone};"><div>{overall}</div></div>
                    <div>
                        <div class="rai-score-title">Resume score (estimate)</div>
                        <div class="rai-score-label">{ui.score_label(overall)} · {escape(facts)}</div>
                    </div>
                </div>
                <div class="rai-cat">{bars}</div>
            </div>
            """
        )

    with right:
        if analysis.get("summary"):
            ui.notice("🧠", analysis["summary"])
            st.write("")

        flags = analysis.get("red_flags") or []

        if flags:
            st.markdown("**🚩 Red flags**")
            for flag in flags:
                st.markdown(f"- {flag}")
        else:
            st.html(ui.pill("✓ No red flags found", "success"))

        recommendations = analysis.get("recommendations") or []

        if recommendations:
            st.markdown("**🎯 Top improvements**")
            for index, item in enumerate(recommendations[:5], start=1):
                st.markdown(f"{index}. {item}")


def _checks_tab(analysis):

    checks = analysis.get("checks") or []

    passed = sum(1 for c in checks if c["status"] == "pass")
    st.caption(f"{passed} of {len(checks)} checks passed. These checks are rule-based, so the same resume always gets the same result.")

    for category in ["ATS readability", "Content", "Impact"]:
        items = [c for c in checks if c["category"] == category]

        if not items:
            continue

        st.markdown(f"**{category}**")

        rows = []
        for check in items:
            fix = (
                f'<div style="color:#4f46e5; font-size:12.5px; margin-top:2px;">Fix: {escape(check["fix"])}</div>'
                if check["status"] != "pass" and check.get("fix") else ""
            )
            rows.append(
                f"""
                <div style="display:flex; gap:12px; padding:10px 0; border-bottom:1px solid #eef0f5;">
                    <div style="font-size:16px;">{STATUS_ICONS[check['status']]}</div>
                    <div>
                        <div style="font-weight:600; color:#101828; font-size:14px;">{escape(check['label'])}</div>
                        <div style="color:#5d6b82; font-size:13px;">{escape(check['detail'])}</div>
                        {fix}
                    </div>
                </div>
                """
            )

        st.html(f'<div class="rai-card" style="padding:6px 18px; margin-bottom:12px;">{"".join(rows)}</div>')


def _reviewer_card(icon, title, data, body_field, lists, badge=""):

    score = data.get("score")
    score_text = f"{score}/100" if score is not None else "—"

    sections = ""
    for field, label in lists:
        items = data.get(field) or []
        if items:
            sections += (
                f'<div class="rai-tips-title" style="margin-top:12px;">{escape(label)}</div><ul style="margin:4px 0 0 18px; padding:0;">'
                + "".join(f'<li style="font-size:13px; color:#344054; margin:3px 0;">{escape(i)}</li>' for i in items)
                + "</ul>"
            )

    st.html(
        f"""
        <div class="rai-card">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <div class="rai-card-title" style="margin:0;">{icon} {escape(title)}</div>
                <div style="font-weight:800; font-size:18px; color:#101828;">{score_text}</div>
            </div>
            <div style="margin-top:6px;">{badge}</div>
            <div class="rai-card-text" style="margin-top:8px;">{escape(data.get(body_field, ''))}</div>
            {sections}
        </div>
        """
    )


def _panel_tab(analysis):

    panel = analysis.get("panel", {})

    st.caption("Three AI reviewers read your resume from different angles. Their scores are opinions to learn from, not official results.")

    col1, col2, col3 = st.columns(3, gap="medium")

    with col1:
        _reviewer_card("🤖", "ATS parser", panel.get("ats_parser", {}), "verdict", [("findings", "Findings")])

    with col2:
        recruiter = panel.get("recruiter", {})
        shortlist = recruiter.get("shortlist", "Maybe")
        _reviewer_card(
            "👀", "Recruiter", recruiter, "first_impression",
            [("strengths", "Stands out"), ("concerns", "Concerns")],
            badge=ui.pill(f"Shortlist: {shortlist}", SHORTLIST_TONES.get(shortlist, "neutral")),
        )

    with col3:
        _reviewer_card(
            "👔", "Hiring manager", panel.get("hiring_manager", {}), "technical_fit",
            [("strengths", "Fit"), ("gaps", "Gaps"), ("interview_questions", "Likely interview questions")],
        )


def _keywords_tab(analysis):

    coverage = analysis.get("match_percentage", 0)

    st.progress(min(max(coverage / 100, 0.0), 1.0), text=f"{coverage:.0f}% of job keywords found in your resume")

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**✅ Found in your resume**")
        ui.chips(analysis.get("matched_keywords"), "success", "None of the job keywords were found.")

    with col2:
        st.markdown("**⚠️ Missing from your resume**")
        ui.chips(analysis.get("missing_keywords"), "warning", "Every job keyword was found.")

    ui.notice(
        "💡",
        "Add a missing keyword only if you genuinely have that skill: mention it in your skills "
        "list and, ideally, in a project bullet that shows you used it. Never add skills you do not have.",
    )

    _job_highlight(analysis)


def _job_highlight(analysis):
    """Job description with found (green) and missing (amber) keywords marked."""

    job_text = st.session_state.get("ats_job_text", "")

    if not job_text.strip():
        return

    st.write("")

    with st.expander("🔍  See keywords inside the job description", expanded=False):
        st.html(
            '<div style="font-size:13px; color:#475467; margin-bottom:8px;">'
            + ui.pill("Found in your resume", "success") + " "
            + ui.pill("Missing from your resume", "warning")
            + "</div>"
            '<div class="rai-card" style="font-size:14px; line-height:1.75; max-height:420px; overflow:auto;">'
            + highlight_html(job_text, analysis.get("matched_keywords"), analysis.get("missing_keywords"))
            + "</div>"
        )


def _improve_tab(analysis):

    feedback = analysis.get("section_feedback") or []

    if feedback:
        st.markdown("**Section-by-section feedback**")
        for item in feedback:
            st.html(
                f"""
                <div class="rai-card" style="margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div class="rai-card-title" style="margin:0;">{escape(item['section'])}</div>
                        {ui.pill(item['rating'], RATING_TONES.get(item['rating'], 'neutral'))}
                    </div>
                    <div class="rai-card-text" style="margin-top:6px;">{escape(item['feedback'])}</div>
                </div>
                """
            )

    rewrites = analysis.get("bullet_rewrites") or []

    if rewrites:
        st.markdown("**Suggested rewrites**")
        st.caption("The same facts, stronger wording. Copy what you like into Resume Builder → Edit text.")
        for item in rewrites:
            st.html(
                f"""
                <div class="rai-card" style="margin-bottom:10px;">
                    <div style="font-size:12px; font-weight:700; color:#b91c1c; letter-spacing:.05em;">BEFORE</div>
                    <div style="font-size:13.5px; color:#5d6b82; margin:2px 0 10px; text-decoration:line-through; text-decoration-color:#fca5a5;">{escape(item['original'])}</div>
                    <div style="font-size:12px; font-weight:700; color:#0f766e; letter-spacing:.05em;">AFTER</div>
                    <div style="font-size:14px; color:#101828; margin:2px 0 8px; font-weight:500;">{escape(item['improved'])}</div>
                    <div style="font-size:12.5px; color:#5d6b82;">{escape(item.get('reason', ''))}</div>
                </div>
                """
            )

    formatting = analysis.get("formatting_feedback") or []

    if formatting:
        st.markdown("**Formatting**")
        for item in formatting:
            st.markdown(f"- {item}")

    if not (feedback or rewrites or formatting):
        st.caption("No additional suggestions were returned.")


def _downloads(analysis):

    profile = st.session_state.get("user_profile") or {}
    name = profile.get("full_name", "")
    source = st.session_state.get("ats_resume_name", "")

    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        try:
            st.download_button(
                "Download PDF report", data=build_ats_report_pdf(analysis, name, source),
                file_name=safe_filename(name, "Resume_Review", extension="pdf"),
                mime="application/pdf", type="primary", icon="⬇️", use_container_width=True,
            )
        except Exception as error:
            log_error("ATS report PDF failed", error)
            st.error("The PDF report could not be created.")

    with col2:
        st.download_button(
            "Download data (JSON)", data=json.dumps(analysis, indent=2, ensure_ascii=False),
            file_name=safe_filename(name, "Resume_Review", extension="json"),
            mime="application/json", icon="🗂️", use_container_width=True,
        )

    with col3:
        if st.button("Clear review", icon="🗑️", use_container_width=True):
            st.session_state.pop("ats_analysis", None)
            st.session_state.pop("ats_resume_name", None)
            st.rerun()


# ---------------------------------------------------------------
# Page
# ---------------------------------------------------------------

def render_ats_analyzer():

    ui.page_header(
        "🎯",
        "ATS & HR Review",
        "Check your resume the way an ATS and a hiring panel would: readability, "
        "keywords, content quality and impact, with specific fixes.",
        eyebrow="AI Review",
    )

    profile = st.session_state.get("user_profile") or {}

    flash = st.session_state.pop("ats_flash", None)
    if flash:
        st.success(flash)

    with st.container(border=True):
        resume_input, _, source_name = _resume_input()

        job_description = st.text_area(
            "Target job description",
            value=profile.get("job_description", ""),
            placeholder="Paste the complete job description: responsibilities, required skills and qualifications.",
            height=170,
            key="ats_job_description",
            max_chars=15000,
        )

        has_result = bool(st.session_state.get("ats_analysis"))

        if st.button("🔄  Review again" if has_result else "🚀  Review my resume", type="primary", use_container_width=True):

            if resume_input is None:
                st.error("Please upload a resume, or generate one in Resume Builder first.")
            elif not job_description.strip():
                st.error("Please paste the target job description.")
            else:
                _run_analysis(resume_input, source_name, job_description)

    analysis = st.session_state.get("ats_analysis")

    if not analysis:
        st.write("")
        ui.empty_state("📊", "No review yet", "Choose a resume, paste a job description and click Review to see your results.")
        return

    # Reviews saved before this upgrade lack the new fields.
    if "checks" not in analysis:
        st.info("This review was made with an earlier version. Click Review again for the full ATS & HR panel review.")
        return

    ui.section_title("Your review", f"Source: {st.session_state.get('ats_resume_name', 'resume')}")

    _score_header(analysis)

    st.write("")

    tabs = st.tabs(["ATS checks", "Hiring panel", "Keywords", "Improvements"])

    with tabs[0]:
        _checks_tab(analysis)
    with tabs[1]:
        _panel_tab(analysis)
    with tabs[2]:
        _keywords_tab(analysis)
    with tabs[3]:
        _improve_tab(analysis)

    st.write("")
    ui.notice(
        "ℹ️",
        "The resume score is an application-level estimate combining keyword coverage (35%) "
        "and rule-based checks (65%). It is not an official score from any commercial ATS; "
        "employers' systems differ.",
    )

    st.write("")
    _downloads(analysis)
