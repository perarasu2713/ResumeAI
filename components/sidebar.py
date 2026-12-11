"""
Sidebar navigation for ResumeAI.

Page names stay plain strings so routing in app.py is simple;
icons are added only for display through format_func.
"""

import streamlit as st

from services.profile_service import get_workspace_status
from services.usage_limiter import remaining, session_limit


# Grouped by task, as in leading SaaS navigation. Group labels are
# drawn above the first page of each group by group_label_css().
NAV_GROUPS = [
    (None, ["Dashboard"]),
    ("BUILD", ["Personal Information", "Resume Builder", "Phrase Library", "Resume Examples",
               "Cover Letter", "Templates", "Export Documents", "Version History"]),
    ("IMPROVE", ["ATS Resume Analyzer", "Resume Checker", "AI Skill Suggestions", "Job Match"]),
    ("JOB SEARCH", ["Apply-Ready Kit", "Job Tracker", "Interview Coach", "Career Messages", "Portfolio Website"]),
]

PAGES = [page for _, pages in NAV_GROUPS for page in pages]

# Reached from the account card, not listed in the menu (its radio item is hidden).
HIDDEN_PAGES = ["Account Settings"]


def group_label_css():
    """CSS that draws each group label above its first navigation item."""

    rules = []
    position = 1

    for label, pages in NAV_GROUPS:
        if label:
            selector = f'[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type({position})'
            rules.append(f"{selector} {{ margin-top: 30px; }}")
            rules.append(
                f'{selector}::before {{ content: "{label}"; position: absolute; left: 12px; top: -21px; '
                "font-size: 10.5px; font-weight: 700; letter-spacing: 0.09em; color: #8a94a6; pointer-events: none; }"
            )
        position += len(pages)

    hidden_from = len(PAGES) + 1
    rules.append(
        f'[data-testid="stSidebar"] [role="radiogroup"] > label:nth-of-type(n+{hidden_from}) {{ display: none !important; }}'
    )

    return "<style>" + "\n".join(rules) + "</style>"


PAGE_ICONS = {
    "Dashboard": "🏠",
    "Personal Information": "👤",
    "Resume Builder": "📄",
    "Cover Letter": "✉️",
    "AI Skill Suggestions": "🧭",
    "ATS Resume Analyzer": "🎯",
    "Templates": "🎨",
    "Export Documents": "⬇️",
    "Interview Coach": "🎤",
    "Job Tracker": "📋",
    "Career Messages": "💬",
    "Resume Checker": "✅",
    "Job Match": "🧩",
    "Version History": "🕘",
    "Portfolio Website": "🌐",
    "Phrase Library": "📚",
    "Resume Examples": "🗂️",
    "Apply-Ready Kit": "🚀",
}


def _format_page(page):
    return f"{PAGE_ICONS.get(page, '•')}   {page}"


def _status_row(label, done):

    mark = '<b class="rai-ok">●  Done</b>' if done else '<b class="rai-todo">○  Pending</b>'

    return f'<div class="rai-progress-row"><span>{label}</span>{mark}</div>'


def render_sidebar(user=None, on_logout=None, on_delete=None):

    with st.sidebar:

        st.html(
            """
            <div class="rai-brand">
                <div class="rai-brand-mark">R</div>
                <div>
                    <div class="rai-brand-name">Resume<span>AI</span></div>
                    <div class="rai-brand-tag">AI resume &amp; cover letter builder</div>
                </div>
            </div>
            """
        )

        if user is not None:
            from components.account_menu import render_account_menu

            render_account_menu(user, on_logout, on_delete)

        st.html(group_label_css())

        if st.session_state.get("nav_page") not in PAGES + HIDDEN_PAGES:
            st.session_state.nav_page = "Dashboard"

        selected_page = st.radio(
            "Main Navigation",
            PAGES + HIDDEN_PAGES,
            key="nav_page",
            format_func=_format_page,
            label_visibility="collapsed",
        )

        status = get_workspace_status(st.session_state)

        checks = [
            ("Profile ready", status["profile_saved"]),
            ("Resume", status["resume_ready"]),
            ("Cover letter", status["cover_letter_ready"]),
            ("Skill analysis", status["skill_match"] is not None),
            ("ATS analysis", status["ats_coverage"] is not None),
        ]
        done = sum(1 for _, ok in checks if ok)
        percent = round(done / len(checks) * 100)
        rows = "".join(_status_row(label, ok) for label, ok in checks)

        st.html(
            f"""
            <div class="rai-nav-label" style="margin-top:24px;">YOUR PROGRESS</div>
            <div class="rai-progress-card">
                <div class="rai-progress-head"><span>{done} of {len(checks)} steps done</span><b>{percent}%</b></div>
                <div class="rai-meter good"><span style="width:{percent}%"></span></div>
                {rows}
            </div>
            """
        )

        left = remaining()

        if left is not None:
            st.html(
                f'''<div class="rai-footer" style="padding-top:12px;">AI requests left this session: <b>{left}</b> of {session_limit()}</div>'''
            )

        backup = st.session_state.get("ai_backup_uses", 0)

        if backup:
            st.html(
                f'<div class="rai-notice" style="margin-top:10px; font-size:12px;">🔁 <span>Gemini was busy or out of quota. '
                f'{backup} answer{"s" if backup != 1 else ""} in this session came from the backup AI (Groq).</span></div>'
            )

        st.html('<div class="rai-footer">ResumeAI v1.8 · Powered by Gemini</div>')

    return selected_page
