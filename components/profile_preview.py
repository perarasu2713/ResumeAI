"""
Live resume-style preview of the career profile.

Rendered directly from the profile data (no AI), so it updates
instantly as the user types, like the split-screen preview in
leading resume builders. All text is HTML-escaped.
"""

from html import escape

import streamlit as st

from services.profile_service import filled_entries, split_items, split_lines


def _e(text):
    return escape(str(text or "").strip())


def _dates(entry):

    start = str(entry.get("start") or "").strip()
    end = "Present" if entry.get("current") else str(entry.get("end") or "").strip()

    if start and end:
        return f"{_e(start)} – {_e(end)}"

    return _e(start or end)


def _bullets(text):

    lines = split_lines(text)

    if not lines:
        return ""

    return "<ul>" + "".join(f"<li>{_e(line)}</li>" for line in lines) + "</ul>"


def _section(title, body):

    if not body:
        return ""

    return f"<h5>{_e(title)}</h5>{body}"


def build_preview_html(profile):

    profile = profile or {}

    name = _e(profile.get("full_name")) or '<span class="rai-paper-empty">Your Name</span>'
    headline = _e(profile.get("headline") or profile.get("target_role"))

    contact_parts = [
        profile.get(key) for key in ("location", "phone", "email", "linkedin", "github", "portfolio")
        if str(profile.get(key) or "").strip()
    ]
    contact = " · ".join(_e(part) for part in contact_parts)

    summary = f"<div>{_e(profile.get('summary'))}</div>" if str(profile.get("summary") or "").strip() else ""

    skill_rows = []
    for label, key in (("Technical", "technical_skills"), ("Tools", "tools"), ("Soft skills", "soft_skills")):
        items = split_items(profile.get(key))
        if items:
            skill_rows.append(f"<div><b>{label}:</b> {_e(', '.join(items))}</div>")
    skills = "".join(skill_rows)

    experience = "".join(
        f"""<div class="rai-entry">
            <div class="rai-entry-head">{_e(e.get('title'))}{' · ' + _e(e.get('company')) if e.get('company') else ''}<span>{_dates(e)}</span></div>
            <div class="rai-entry-sub">{_e(e.get('type'))}{' · ' + _e(e.get('location')) if e.get('location') else ''}</div>
            {_bullets(e.get('highlights'))}
        </div>"""
        for e in filled_entries(profile, "experience") if isinstance(e, dict)
    )

    projects = "".join(
        f"""<div class="rai-entry">
            <div class="rai-entry-head">{_e(p.get('name'))}<span>{_dates(p)}</span></div>
            <div class="rai-entry-sub">{_e(p.get('technologies'))}</div>
            {_bullets(p.get('highlights'))}
        </div>"""
        for p in filled_entries(profile, "projects") if isinstance(p, dict)
    )

    education = "".join(
        f"""<div class="rai-entry">
            <div class="rai-entry-head">{_e(ed.get('degree'))}{' in ' + _e(ed.get('field')) if ed.get('field') else ''}<span>{_dates(ed)}</span></div>
            <div class="rai-entry-sub">{_e(ed.get('institution'))}{' · ' + _e(ed.get('grade')) if ed.get('grade') else ''}</div>
        </div>"""
        for ed in filled_entries(profile, "education") if isinstance(ed, dict)
    )

    certifications = "".join(
        f"<li>{_e(c.get('name'))}{' – ' + _e(c.get('issuer')) if c.get('issuer') else ''}{' (' + _e(c.get('date')) + ')' if c.get('date') else ''}</li>"
        for c in filled_entries(profile, "certifications") if isinstance(c, dict)
    )

    achievements = "".join(
        f"<li>{_e(a.get('title'))}{': ' + _e(a.get('details')) if a.get('details') else ''}</li>"
        for a in filled_entries(profile, "achievements") if isinstance(a, dict)
    )

    languages = ", ".join(
        f"{_e(l.get('language'))} ({_e(l.get('proficiency'))})"
        for l in filled_entries(profile, "languages") if isinstance(l, dict) and l.get("language")
    )

    body = "".join([
        _section("Summary", summary),
        _section("Skills", skills),
        _section("Experience", experience),
        _section("Projects", projects),
        _section("Education", education),
        _section("Certifications", f"<ul>{certifications}</ul>" if certifications else ""),
        _section("Achievements", f"<ul>{achievements}</ul>" if achievements else ""),
        _section("Languages", f"<div>{languages}</div>" if languages else ""),
    ])

    if not body:
        body = '<p class="rai-paper-empty" style="margin-top:16px;">Start filling in your profile. Your details appear here as you type.</p>'

    return f"""
    <div class="rai-paper">
        <div class="rai-paper-name">{name}</div>
        {'<div class="rai-paper-headline">' + headline + '</div>' if headline else ''}
        {'<div class="rai-paper-contact">' + contact + '</div>' if contact else ''}
        {body}
    </div>
    """


def render_profile_preview(profile):
    st.html(build_preview_html(profile))
