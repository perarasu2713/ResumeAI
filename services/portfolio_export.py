"""
Personal portfolio website export (no AI).

Inspired by the website builders in Kickresume and Resume.io:
the profile becomes one responsive, self-contained HTML page
(no external files, no tracking) that the user can open locally
or publish free on GitHub Pages or Netlify.

Every value is HTML-escaped and only http(s)/mailto/tel links are
allowed, so profile text can never inject code into the page.
"""

import re
from html import escape

from services.profile_service import filled_entries, split_items, split_lines


DEFAULT_ACCENT = "#4f46e5"


def safe_url(url):
    """Return a safe link or "" (blocks javascript: and other schemes)."""

    url = (url or "").strip()

    if not url:
        return ""

    if re.match(r"^(https?://|mailto:|tel:)", url, re.IGNORECASE):
        return url

    if re.match(r"^[\w.-]+\.[a-z]{2,}(/.*)?$", url, re.IGNORECASE):
        return "https://" + url

    return ""


def _accent(value):
    return value if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value) else DEFAULT_ACCENT


def _e(value):
    return escape(str(value or "").strip())


def _dates(entry):
    start, end = (entry.get("start") or "").strip(), (entry.get("end") or "").strip()

    if entry.get("current"):
        end = "Present"

    return " – ".join(part for part in (start, end) if part)


def _list(text):
    items = split_lines(text)
    return "<ul>" + "".join(f"<li>{_e(i)}</li>" for i in items) + "</ul>" if items else ""


def _section(section_id, title, body):
    if not body:
        return ""
    return f'<section id="{section_id}"><h2>{_e(title)}</h2>{body}</section>'


def _contact_buttons(profile):

    links = [
        ("Email", "mailto:" + profile.get("email", "").strip() if profile.get("email") else ""),
        ("LinkedIn", profile.get("linkedin")),
        ("GitHub", profile.get("github")),
        ("Portfolio", profile.get("portfolio")),
    ]

    buttons = []

    for label, url in links:
        url = safe_url(url)
        if url:
            buttons.append(f'<a class="btn" href="{escape(url, quote=True)}" target="_blank" rel="noopener">{label}</a>')

    return "".join(buttons)


def _skills(profile):

    groups = [("Technical", profile.get("technical_skills")), ("Tools", profile.get("tools")), ("Soft skills", profile.get("soft_skills"))]
    rows = []

    for label, value in groups:
        items = split_items(value)
        if items:
            rows.append(f'<div class="skill-row"><span class="skill-label">{label}</span>'
                        + "".join(f'<span class="chip">{_e(i)}</span>' for i in items) + "</div>")

    return "".join(rows)


def _projects(profile):

    cards = []

    for p in filled_entries(profile, "projects"):
        link = safe_url(p.get("link"))
        title = _e(p.get("name"))
        if link:
            title = f'<a href="{escape(link, quote=True)}" target="_blank" rel="noopener">{title} ↗</a>'

        tech = "".join(f'<span class="chip small">{_e(t)}</span>' for t in split_items(p.get("technologies")))
        meta = " · ".join(x for x in (_e(p.get("role")), _e(_dates(p))) if x)

        cards.append(f'<article class="card"><h3>{title}</h3>'
                     + (f'<div class="meta">{meta}</div>' if meta else "")
                     + (f'<div class="chips">{tech}</div>' if tech else "")
                     + _list(p.get("highlights")) + "</article>")

    return f'<div class="grid">{"".join(cards)}</div>' if cards else ""


def _timeline(entries, title_key, org_key, extra_key=None):

    items = []

    for entry in entries:
        org = ", ".join(x for x in (_e(entry.get(org_key)), _e(entry.get("location"))) if x)
        heading = _e(entry.get(title_key))
        if entry.get("field") and title_key == "degree":
            heading += f" in {_e(entry.get('field'))}"

        extra = _e(entry.get(extra_key)) if extra_key else ""

        items.append(
            '<div class="item"><div class="item-head">'
            f'<h3>{heading}</h3><span class="date">{_e(_dates(entry))}</span></div>'
            + (f'<div class="meta">{org}</div>' if org else "")
            + (f'<div class="meta">{extra}</div>' if extra else "")
            + _list(entry.get("highlights")) + "</div>"
        )

    return "".join(items)


def build_portfolio_html(profile, accent=None):
    """Complete standalone HTML page for the profile."""

    profile = profile or {}
    name = _e(profile.get("full_name")) or "Your Name"
    headline = _e(profile.get("headline") or profile.get("target_role"))
    location = _e(profile.get("location"))
    colour = _accent(accent)

    certifications = "".join(
        f'<li><b>{_e(c.get("name"))}</b>'
        + (f' — {_e(c.get("issuer"))}' if c.get("issuer") else "")
        + (f' <span class="date">{_e(c.get("date"))}</span>' if c.get("date") else "") + "</li>"
        for c in filled_entries(profile, "certifications")
    )
    achievements = "".join(
        f'<li><b>{_e(a.get("title"))}</b>'
        + (f' — {_e(a.get("details"))}' if a.get("details") else "")
        + (f' <span class="date">{_e(a.get("date"))}</span>' if a.get("date") else "") + "</li>"
        for a in filled_entries(profile, "achievements")
    )

    sections = [
        _section("about", "About", f'<p class="lead">{_e(profile.get("summary"))}</p>' if profile.get("summary") else ""),
        _section("skills", "Skills", _skills(profile)),
        _section("projects", "Projects", _projects(profile)),
        _section("experience", "Experience", _timeline(filled_entries(profile, "experience"), "title", "company")),
        _section("education", "Education", _timeline(filled_entries(profile, "education"), "degree", "institution", "grade")),
        _section("certifications", "Certifications", f"<ul class='plain'>{certifications}</ul>" if certifications else ""),
        _section("achievements", "Achievements", f"<ul class='plain'>{achievements}</ul>" if achievements else ""),
    ]

    nav = "".join(
        f'<a href="#{sid}">{label}</a>'
        for sid, label, html in zip(
            ["about", "skills", "projects", "experience", "education", "certifications", "achievements"],
            ["About", "Skills", "Projects", "Experience", "Education", "Certifications", "Achievements"],
            sections,
        )
        if html
    )

    initials = "".join(part[0] for part in (profile.get("full_name") or "Y N").split()[:2]).upper()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}{" | " + headline if headline else ""}</title>
<meta name="description" content="{name} — {headline}">
<style>
:root {{ --accent: {colour}; --ink: #101828; --muted: #475467; --line: #e4e7ec; --bg: #f8fafc; }}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; font-family: Inter, "Segoe UI", system-ui, -apple-system, Arial, sans-serif; color: var(--ink); background: var(--bg); line-height: 1.6; }}
a {{ color: var(--accent); text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
header.hero {{ background: linear-gradient(135deg, var(--accent), #0f172a); color: #fff; padding: 72px 24px 64px; }}
.wrap {{ max-width: 960px; margin: 0 auto; }}
.avatar {{ width: 72px; height: 72px; border-radius: 20px; background: rgba(255,255,255,.18); display: grid; place-items: center; font-size: 28px; font-weight: 800; margin-bottom: 18px; }}
.hero h1 {{ font-size: clamp(32px, 6vw, 52px); margin: 0; letter-spacing: -0.02em; }}
.hero .headline {{ font-size: 20px; opacity: .92; margin: 6px 0 4px; }}
.hero .location {{ opacity: .75; }}
.actions {{ margin-top: 24px; display: flex; flex-wrap: wrap; gap: 10px; }}
.btn {{ display: inline-block; padding: 10px 18px; border-radius: 999px; background: #fff; color: var(--accent); font-weight: 600; }}
.btn:hover {{ text-decoration: none; opacity: .9; }}
nav {{ position: sticky; top: 0; background: rgba(255,255,255,.92); backdrop-filter: blur(8px); border-bottom: 1px solid var(--line); z-index: 5; }}
nav .wrap {{ display: flex; gap: 22px; overflow-x: auto; padding: 14px 24px; }}
nav a {{ color: var(--muted); font-weight: 600; font-size: 14px; white-space: nowrap; }}
main {{ padding: 8px 24px 48px; }}
section {{ padding: 36px 0 8px; }}
h2 {{ font-size: 24px; margin: 0 0 18px; position: relative; padding-left: 14px; }}
h2::before {{ content: ""; position: absolute; left: 0; top: 6px; bottom: 6px; width: 4px; border-radius: 4px; background: var(--accent); }}
h3 {{ margin: 0; font-size: 17px; }}
.lead {{ font-size: 17px; color: var(--muted); margin: 0; }}
.skill-row {{ margin-bottom: 12px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
.skill-label {{ font-weight: 700; min-width: 110px; color: var(--muted); font-size: 14px; }}
.chip {{ display: inline-block; padding: 5px 12px; border-radius: 999px; background: #fff; border: 1px solid var(--line); font-size: 14px; }}
.chip.small {{ font-size: 12px; padding: 3px 10px; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(270px, 1fr)); gap: 18px; }}
.card, .item {{ background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 20px 22px; box-shadow: 0 1px 2px rgba(16,24,40,.04); }}
.card {{ transition: transform .15s, box-shadow .15s; }}
.card:hover {{ transform: translateY(-3px); box-shadow: 0 12px 24px rgba(16,24,40,.08); }}
.item {{ margin-bottom: 14px; }}
.item-head {{ display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; }}
.meta, .date {{ color: var(--muted); font-size: 14px; }}
ul {{ margin: 10px 0 0; padding-left: 20px; }}
li {{ margin-bottom: 4px; }}
ul.plain {{ padding-left: 18px; }}
footer {{ text-align: center; color: var(--muted); font-size: 13px; padding: 28px 24px 40px; border-top: 1px solid var(--line); }}
@media print {{ nav {{ display: none; }} header.hero {{ padding: 32px 24px; }} .card:hover {{ transform: none; }} }}
</style>
</head>
<body>
<header class="hero"><div class="wrap">
<div class="avatar">{escape(initials)}</div>
<h1>{name}</h1>
{f'<div class="headline">{headline}</div>' if headline else ''}
{f'<div class="location">📍 {location}</div>' if location else ''}
<div class="actions">{_contact_buttons(profile)}</div>
</div></header>
<nav><div class="wrap">{nav}</div></nav>
<main><div class="wrap">
{"".join(sections)}
</div></main>
<footer>© {name} · Built with ResumeAI</footer>
</body>
</html>
"""
