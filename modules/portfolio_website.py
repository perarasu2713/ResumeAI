"""
Portfolio Website page (no AI).

Turns the career profile into a one-page personal website, as the
website builders in Kickresume and Resume.io do. The page is a
single HTML file that can be published free on GitHub Pages.
"""

import streamlit as st
import streamlit.components.v1 as components

from components import ui
from services.export_utils import safe_filename
from services.portfolio_export import build_portfolio_html
from services.profile_service import filled_entries


PUBLISH_STEPS = [
    "Download the file below. It is already named index.html.",
    "On GitHub, create a new public repository named <your-username>.github.io.",
    "Click “Add file → Upload files”, upload index.html and click “Commit changes”.",
    "Open Settings → Pages and check that the source is the main branch.",
    "After about a minute your site is live at https://<your-username>.github.io.",
]


def _checklist(profile):
    """What makes the website stronger, from the profile."""

    items = [
        ("Professional summary (shown as About)", bool(profile.get("summary"))),
        ("Headline", bool(profile.get("headline"))),
        ("At least 2 projects", len(filled_entries(profile, "projects")) >= 2),
        ("Project links (GitHub or live demo)", any(p.get("link") for p in filled_entries(profile, "projects"))),
        ("LinkedIn or GitHub link", bool(profile.get("linkedin") or profile.get("github"))),
    ]

    st.html(
        '<div class="rai-card"><div class="rai-tips-title">Website checklist</div>'
        + "".join(
            f'<div class="rai-tip"><span>{"✅" if done else "⬜"} {ui.clean(label)}</span></div>'
            for label, done in items
        )
        + "</div>"
    )
    st.caption("Missing items can be added in Personal Information; the website updates instantly.")


def render_portfolio_website():

    ui.page_header(
        "🌐",
        "Portfolio Website",
        "Turn your profile into a personal website in one click: responsive, fast and "
        "free to publish on GitHub Pages. Recruiters can see your projects in one place.",
        eyebrow="Instant Tools",
    )

    profile = st.session_state.get("user_profile") or {}

    if not (profile.get("full_name") or "").strip():
        ui.empty_state("🌐", "Add your details first", "Fill in your career profile; your website is built from it.")
        st.button("Go to Personal Information", type="primary", icon="➡️",
                  on_click=lambda: st.session_state.update(nav_page="Personal Information"), key="pf_goto_profile")
        return

    left, right = st.columns([2.2, 1], gap="large")

    with right:
        accent = ui.color_picker(key="site_color", label="Website colour")
        html = build_portfolio_html(profile, accent)

        st.download_button(
            "Download website (index.html)",
            data=html,
            file_name="index.html",
            mime="text/html",
            type="primary",
            icon="⬇️",
            use_container_width=True,
            key="site_download",
        )
        st.caption(f"Single file, {len(html) // 1024 + 1} KB, no tracking or external files.")

        _checklist(profile)

        with st.expander("🚀 Publish free on GitHub Pages"):
            for number, step in enumerate(PUBLISH_STEPS, start=1):
                st.markdown(f"{number}. {step}")

        st.download_button(
            "Download a copy named after you",
            data=html,
            file_name=safe_filename(profile.get("full_name", ""), "Portfolio", extension="html"),
            mime="text/html",
            icon="💾",
            use_container_width=True,
            key="site_download_named",
        )

    with left:
        st.markdown("**Live preview**")
        components.html(html, height=900, scrolling=True)

    ui.notice("🔒", "Anyone with the link can see this page. It shows your email and profile links; "
                    "your phone number is never included.")
