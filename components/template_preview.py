"""
HTML rendering of resume templates for in-app previews.

Uses the same document model and template definitions as the PDF
export. Fonts fall back to Calibri / Cambria, which Carlito /
Caladea (used in the PDF) are metric-compatible with, so the
preview closely matches the download.
"""

from html import escape

import streamlit as st

from services.resume_document import contact_link, display_contact, inline_to_markup
from services.template_registry import (
    TEMPLATES,
    tint,
    arrange_sections,
    resolve_template,
    section_label,
)


# Kept for compatibility with the original tests and modules.
TEMPLATE_CONFIG = {
    name: {
        "description": template["description"],
        "layout": template["layout"],
        "accent": template["accent"],
    }
    for name, template in TEMPLATES.items()
}

_FONTS = {
    "sans": "Carlito, Calibri, 'Segoe UI', Arial, sans-serif",
    "serif": "Caladea, Cambria, Georgia, 'Times New Roman', serif",
}


def _heading_css(style, accent):

    if style == "tint":
        return f"background:{tint(accent, 0.1)}; border-left:3px solid {accent}; padding:3px 8px; border-bottom:none;"

    if style == "bar":
        return f"border-left:3px solid {accent}; padding-left:8px; border-bottom:none;"

    if style == "caps":
        return f"font-variant:small-caps; letter-spacing:0.08em; border-bottom:1px solid {accent}; text-align:left;"

    if style == "plain":
        return "border-bottom:none; letter-spacing:0.16em;"

    return f"border-bottom:1.2px solid {accent}; padding-bottom:2px;"


def _contact_html(items):

    parts = []

    for item in items:
        url = contact_link(item)
        label = escape(display_contact(item))
        parts.append(f'<a href="{escape(url)}">{label}</a>' if url else label)

    return " &nbsp;|&nbsp; ".join(parts)


def _block_html(block, compact=False):

    kind = block["type"]

    if kind == "skill":
        return f'<div class="rt-skill"><b>{escape(block["label"])}:</b> {inline_to_markup(block["value"])}</div>'

    if kind == "bullet":
        return f'<ul><li>{inline_to_markup(block["text"])}</li></ul>'

    if kind == "text":
        return f'<p>{inline_to_markup(block["text"])}</p>'

    title = escape(block["title"])
    subtitle = escape(block["subtitle"])
    date = escape(block["date"])

    head = f'<div class="rt-entry-head"><span class="rt-entry-title">{title}</span><span class="rt-date">{date}</span></div>'

    if compact and date:
        head = f'<div class="rt-entry-title">{title}</div><div class="rt-sub">{date}</div>'

    sub = f'<div class="rt-sub">{subtitle}</div>' if subtitle else ""
    lines = "".join(f"<div>{inline_to_markup(line)}</div>" for line in block["lines"])
    bullets = (
        "<ul>" + "".join(f"<li>{inline_to_markup(b)}</li>" for b in block["bullets"]) + "</ul>"
        if block["bullets"] else ""
    )

    return f'<div class="rt-entry">{head}{sub}{lines}{bullets}</div>'


def _sections_html(sections, compact=False):

    html = []

    for section in sections:
        blocks = "".join(_block_html(block, compact) for block in section["items"])
        html.append(f'<section><h4>{escape(section_label(section["title"]))}</h4>{blocks}</section>')

    return "".join(html)


def render_resume_html(document, template_name, accent=None):
    """Return a self-contained HTML page fragment for one template."""

    template = resolve_template(template_name, accent)
    accent = template["accent"]
    font = _FONTS[template["font"]]
    center = template["header_align"] == "center"
    band = template.get("header_style") == "band"
    upper = bool(template.get("name_upper"))
    name_colour = "#ffffff" if band else ("#111827" if template.get("name_ink") else accent)

    if band:
        header_css = f"background:{accent}; color:#fff; margin:-42px -46px 16px; padding:30px 46px 22px;"
        contact_colour = "#ffffff"
    else:
        header_css = "border-bottom:2px solid " + accent + ";" if template.get("header_rule") else ""
        contact_colour = "#4b5563"

    main, sidebar = arrange_sections(document, template_name)

    css = f"""
    <style>
    .rt {{ font-family:{font}; color:#1f2937; background:#fff; padding:42px 46px; font-size:13px; line-height:1.45; }}
    .rt a {{ color:inherit !important; text-decoration:none; }}
    .rt-name {{ font-size:28px; font-weight:700; color:{name_colour}; letter-spacing:{'0.08em' if upper else '0'}; text-transform:{'uppercase' if upper else 'none'}; text-align:{'center' if center else 'left'}; line-height:1.15; }}
    .rt-contact {{ font-size:11.5px; color:{contact_colour}; margin-top:6px; text-align:{'center' if center else 'left'}; }}
    .rt-header {{ padding-bottom:10px; margin-bottom:6px; {header_css} }}
    .rt h4 {{ font-family:{font}; font-size:13px !important; font-weight:700 !important; text-transform:uppercase; color:{accent} !important; margin:16px 0 7px !important; {_heading_css(template['heading_style'], accent)} }}
    .rt-entry {{ margin-bottom:9px; }}
    .rt-entry-head {{ display:flex; justify-content:space-between; gap:12px; }}
    .rt-entry-title {{ font-weight:700; color:#111827; }}
    .rt-date {{ color:#4b5563; white-space:nowrap; font-size:12px; }}
    .rt-sub {{ color:#4b5563; font-style:italic; font-size:12px; }}
    .rt ul {{ margin:3px 0 0 18px; padding:0; }}
    .rt li {{ margin:2px 0; font-size:13px; color:#1f2937; }}
    .rt p {{ margin:0 0 4px; color:#1f2937; font-size:13px; }}
    .rt-skill {{ margin:2px 0; }}
    .rt-grid {{ display:grid; grid-template-columns: 34% 1fr; gap:0; }}
    .rt-side {{ background:{accent}12; padding:18px 18px 18px 22px; margin:0 0 0 -46px; padding-left:46px; }}
    .rt-side .rt-skill b {{ display:block; color:#111827; }}
    .rt-side .rt-skill {{ margin-bottom:6px; }}
    .rt-main {{ padding:4px 0 0 24px; }}
    </style>
    """

    header = f"""
    <div class="rt-header">
        <div class="rt-name">{escape(document["name"])}</div>
        <div class="rt-contact">{_contact_html(document["contact"])}</div>
    </div>
    """

    if template["layout"] == "sidebar":
        body = f"""
        <div class="rt-grid">
            <div class="rt-side">{_sections_html(sidebar, compact=True)}</div>
            <div class="rt-main">{_sections_html(main)}</div>
        </div>
        """
    else:
        body = _sections_html(main)

    # Scope by template and colour, so several designs (or one design
    # in two colours) can appear on the same page without clashing.
    scope = "rt-" + "".join(ch for ch in template_name.lower() if ch.isalnum())
    scope += "-" + template["accent"].lstrip("#").lower()

    return f'{_scope_css(css, scope)}<div class="rt {scope}">{header}{body}</div>'


def _scope_css(css, scope):
    """
    Prefix every rule with the template's own class so several
    templates can be shown on one page without style collisions.
    """

    scoped = []

    for line in css.splitlines():
        stripped = line.strip()

        if stripped.startswith(".rt"):
            first, _, rest = stripped.partition(" ")
            if first == ".rt":
                selector = f".{scope}"
            else:
                selector = f".{scope} {first}"
            line = f"    {selector} {rest}"

        scoped.append(line)

    return "\n".join(scoped)


def render_template_preview(document, template_name, height=None, accent=None):
    """Show a full-size preview inside a paper-style frame."""

    st.html(
        f'<div class="rai-paper" style="padding:0; max-height:{height or 900}px;">'
        f"{render_resume_html(document, template_name, accent)}</div>"
    )


def render_template_thumbnail(document, template_name, accent=None):
    """A scaled-down live preview of the user's own resume."""

    st.html(
        f"""
        <div style="height:330px; overflow:hidden; border:1px solid #e3e7ef; border-radius:10px;
                    background:#fff; box-shadow:0 1px 3px rgba(16,24,40,.08); position:relative;">
            <div style="width:820px; transform:scale(0.36); transform-origin:top left; pointer-events:none;">
                {render_resume_html(document, template_name, accent)}
            </div>
        </div>
        """
    )
