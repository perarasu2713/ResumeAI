"""
Reusable interface components for ResumeAI.

Every function escapes user and AI text before placing it
inside HTML, so names or AI output can never inject markup.
"""

from html import escape

import streamlit as st


def clean(text):
    return escape(str(text if text is not None else ""))


def page_header(icon, title, subtitle, eyebrow="ResumeAI Workspace"):
    """Banner header shown at the top of every page."""

    st.html(
        f"""
        <div class="rai-page-header">
            <div class="rai-page-icon">{clean(icon)}</div>
            <div>
                <div class="rai-eyebrow">{clean(eyebrow)}</div>
                <div class="rai-page-title">{clean(title)}</div>
                <p class="rai-page-subtitle">{clean(subtitle)}</p>
            </div>
        </div>
        """
    )


def section_title(title, hint=""):
    """Section heading with an optional right-aligned hint."""

    st.html(
        f"""
        <div class="rai-section-title">
            <h3>{clean(title)}</h3>
            <span>{clean(hint)}</span>
        </div>
        """
    )


def feature_card(icon, title, text):
    """Glass card with a 3D hover effect."""

    st.html(
        f"""
        <div class="rai-card rai-feature">
            <div class="rai-card-icon">{clean(icon)}</div>
            <div class="rai-card-title">{clean(title)}</div>
            <div class="rai-card-text">{clean(text)}</div>
        </div>
        """
    )


def stat_card(label, value, hint="", percent=None):
    """Metric card with an optional progress meter (0-100)."""

    meter = ""

    if percent is not None:
        width = max(0, min(100, float(percent)))
        meter = f'<div class="rai-meter {score_tone(width)}"><span style="width:{width:.0f}%"></span></div>'

    st.html(
        f"""
        <div class="rai-card rai-stat">
            <div class="rai-stat-label">{clean(label)}</div>
            <div class="rai-stat-value">{clean(value)}</div>
            <div class="rai-stat-hint">{clean(hint)}</div>
            {meter}
        </div>
        """
    )


def score_tone(value):
    """CSS tone for a 0-100 score: good, fair or low."""

    value = float(value or 0)

    if value >= 75:
        return "good"

    if value >= 45:
        return "fair"

    return "low"


def score_label(value):

    tone = score_tone(value)

    return {"good": "Strong", "fair": "Good start", "low": "Needs work"}[tone]


def score_panel(strength, max_tips=5):
    """
    Profile strength ring, category bars and the highest-value
    improvements, each with the points it adds.
    """

    score = int(strength.get("score", 0))
    ring_colour = {"good": "var(--success)", "fair": "#f59e0b", "low": "#ef4444"}[score_tone(score)]

    categories = "".join(
        f"""
        <div class="rai-cat-row"><span>{clean(cat["name"])}</span><b>{cat["earned"]}/{cat["possible"]}</b></div>
        <div class="rai-meter {score_tone(cat["earned"] / cat["possible"] * 100 if cat["possible"] else 0)}">
            <span style="width:{(cat["earned"] / cat["possible"] * 100) if cat["possible"] else 0:.0f}%"></span>
        </div>
        """
        for cat in strength.get("categories", [])
    )

    tips = strength.get("tips", [])[:max_tips]

    if tips:
        tip_rows = "".join(
            f'<div class="rai-tip"><span>{clean(tip["text"])}</span><b>+{tip["gain"]}%</b></div>'
            for tip in tips
        )
        tips_html = f'<div class="rai-tips"><div class="rai-tips-title">Improve your score</div>{tip_rows}</div>'
    else:
        tips_html = '<div class="rai-tips"><div class="rai-tip"><span>Excellent. Your profile is complete.</span><b>✓</b></div></div>'

    st.html(
        f"""
        <div class="rai-card">
            <div class="rai-score">
                <div class="rai-ring" style="--value:{score}; --ring:{ring_colour};"><div>{score}%</div></div>
                <div>
                    <div class="rai-score-title">Profile strength</div>
                    <div class="rai-score-label">{score_label(score)} · a complete profile produces stronger documents</div>
                </div>
            </div>
            <div class="rai-cat">{categories}</div>
            {tips_html}
        </div>
        """
    )


def sticky_marker():
    """Place inside a column to keep that column visible while scrolling."""

    st.html('<div class="rai-sticky"></div>')


def pill(text, tone="neutral"):
    """Return HTML for a small status pill. Tone: success, warning, neutral, primary."""

    if tone not in {"success", "warning", "neutral", "primary"}:
        tone = "neutral"

    return f'<span class="rai-pill rai-pill-{tone}">{clean(text)}</span>'


def empty_state(icon, title, text):
    """Friendly placeholder shown before any results exist."""

    st.html(
        f"""
        <div class="rai-empty">
            <div class="rai-empty-icon">{clean(icon)}</div>
            <div class="rai-empty-title">{clean(title)}</div>
            <div class="rai-empty-text">{clean(text)}</div>
        </div>
        """
    )


def notice(icon, text):
    """Information banner, used for privacy and AI-accuracy notices."""

    st.html(
        f"""
        <div class="rai-notice">
            <span>{clean(icon)}</span>
            <span>{clean(text)}</span>
        </div>
        """
    )


PRIVACY_TEXT = (
    "Privacy: your work is saved to your own account and only you can "
    "see it. To generate content, the text you enter is "
    "sent to Google's Gemini AI. On Gemini's free tier, Google may use "
    "submitted content to improve its products, so avoid entering "
    "sensitive data such as ID numbers. Always review AI-generated "
    "content before using it."
)


def privacy_text():
    """Privacy notice, naming the backup provider only when it is switched on."""

    from config.settings import get_groq_settings

    if get_groq_settings().enabled:
        return PRIVACY_TEXT + (
            " When Gemini is overloaded or its daily limit is reached, requests are sent to the backup "
            "provider Groq instead, under Groq's own terms."
        )

    return PRIVACY_TEXT


def _go_to_profile():
    st.session_state.nav_page = "Personal Information"


def require_ready_profile(purpose):
    """
    Return the profile when it is complete enough for AI tools.
    Otherwise show what is missing, offer a shortcut, and return None.
    """

    from services.profile_service import profile_readiness

    profile = st.session_state.get("user_profile") or {}
    ready, problems = profile_readiness(profile)

    if ready:
        return profile

    empty_state(
        "👤",
        "Complete your career profile first",
        f"Your profile is used to {purpose}. Still needed: "
        + "; ".join(problems[:4]) + ".",
    )

    st.write("")
    st.button(
        "Go to Career Profile",
        type="primary",
        icon="➡️",
        on_click=_go_to_profile,
        key=f"goto_profile_{purpose[:12]}",
    )

    return None


def chips(items, tone="neutral", empty_text="None"):
    """A wrapped row of pills, used for skills and keywords."""

    items = [item for item in (items or []) if str(item).strip()]

    if not items:
        st.caption(empty_text)
        return

    st.html(
        '<div style="display:flex; flex-wrap:wrap; gap:6px; margin:4px 0 8px;">'
        + "".join(pill(item, tone) for item in items)
        + "</div>"
    )


def color_picker(key="template_color", label="Colour"):
    """
    Theme colour selector shown as labelled swatches.
    Returns the chosen hex colour, or None for the template's own colour.
    Stored in st.session_state["template_color"] so every page and
    download uses the same choice.
    """

    from services.template_registry import COLOR_THEMES, theme_name_for

    options = ["Default", *COLOR_THEMES]
    current = theme_name_for(st.session_state.get("template_color")) or "Default"

    # Colour each pill's dot with its theme colour (CSS by position).
    dots = "".join(
        f'.st-key-{key}_box button:nth-child({index + 2}) p::before {{ background:{colour}; }}'
        for index, colour in enumerate(COLOR_THEMES.values())
    )

    st.html(
        f"""
        <style>
        .st-key-{key}_box button p::before {{
            content: ""; display: inline-block; width: 11px; height: 11px;
            border-radius: 50%; margin-right: 6px; vertical-align: -1px;
            background: conic-gradient(#1e3a8a 0 25%, #0f766e 0 50%, #9f1239 0 75%, #111827 0);
        }}
        {dots}
        </style>
        """
    )

    with st.container(key=f"{key}_box"):
        choice = st.pills(
            label,
            options,
            default=current,
            selection_mode="single",
            key=f"{key}_pills",
        )

    accent = COLOR_THEMES.get(choice) if choice and choice != "Default" else None
    st.session_state["template_color"] = accent

    return accent
