"""
Resume template definitions.

One definition drives both the HTML preview and the PDF export,
so what users see is what they download.

Keys:
    layout          "single" or "sidebar"
    font            "sans" (Carlito, Calibri-compatible) or "serif" (Caladea, Cambria-compatible)
    accent          main colour for headings and lines
    header_align    "left" or "center"
    heading_style   "rule" (underline), "bar" (left bar), "caps" (small caps + rule), "plain"
    section_order   preferred order; sections not listed keep their position after these
    sidebar         sections placed in the sidebar (sidebar layout only)
    ats             how reliably automated systems read this design
    category        gallery filter: Simple, Modern, Creative or Formal
    header_style    "plain" (default) or "band" (name on a full-width accent band)
    name_upper      True to print the name in capitals
    name_ink        True to print the name in near-black instead of the accent

All designs are single text flows (or one sidebar), with real text
everywhere, so ATS software can read them. Colour is decoration only.
"""

DEFAULT_TEMPLATE = "Professional"

TEMPLATES = {
    "Professional": {
        "category": "Simple",
        "description": "Clean single column with a navy accent. The safest choice for any application.",
        "best_for": "All roles · campus placements · large companies",
        "layout": "single",
        "font": "sans",
        "accent": "#1e3a8a",
        "header_align": "left",
        "heading_style": "rule",
        "header_rule": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "WORK EXPERIENCE",
            "INTERNSHIPS", "PROJECTS", "EDUCATION", "CERTIFICATIONS",
            "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Modern": {
        "category": "Modern",
        "description": "Two-column design with a tinted sidebar for skills, education and credentials.",
        "best_for": "Startups · product companies · referrals and email applications",
        "layout": "sidebar",
        "font": "sans",
        "accent": "#4f46e5",
        "header_align": "left",
        "heading_style": "bar",
        "ats": "Good",
        "sidebar": ["TECHNICAL SKILLS", "EDUCATION", "CERTIFICATIONS", "LANGUAGES"],
        "section_order": [
            "PROFESSIONAL SUMMARY", "WORK EXPERIENCE", "INTERNSHIPS",
            "PROJECTS", "ACHIEVEMENTS",
        ],
    },
    "Minimal": {
        "category": "Simple",
        "description": "Monochrome, centred header and generous spacing. Quiet and elegant.",
        "best_for": "Design-aware teams · consulting · research",
        "layout": "single",
        "font": "sans",
        "accent": "#111827",
        "header_align": "center",
        "heading_style": "plain",
        "name_upper": True,
        "name_ink": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "WORK EXPERIENCE", "INTERNSHIPS",
            "PROJECTS", "EDUCATION", "TECHNICAL SKILLS", "CERTIFICATIONS",
            "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Technical": {
        "category": "Modern",
        "description": "Skills and projects first, compact spacing and a teal accent for engineering roles.",
        "best_for": "Software, data and AI roles · hackathon-heavy profiles",
        "layout": "single",
        "font": "sans",
        "accent": "#0f766e",
        "header_align": "left",
        "heading_style": "bar",
        "header_rule": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "TECHNICAL SKILLS", "PROJECTS",
            "INTERNSHIPS", "WORK EXPERIENCE", "EDUCATION", "CERTIFICATIONS",
            "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Classic": {
        "category": "Formal",
        "description": "Traditional serif layout in the style of university career-office resumes.",
        "best_for": "Finance · government · higher studies · formal applications",
        "layout": "single",
        "font": "serif",
        "accent": "#111111",
        "header_align": "center",
        "heading_style": "caps",
        "ats": "Excellent",
        "section_order": [
            "EDUCATION", "PROFESSIONAL SUMMARY", "WORK EXPERIENCE",
            "INTERNSHIPS", "PROJECTS", "TECHNICAL SKILLS",
            "CERTIFICATIONS", "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Executive": {
        "category": "Formal",
        "description": "Bold navy header band with your name in white, and crisp ruled sections.",
        "best_for": "Leadership roles · MBA · senior and client-facing positions",
        "layout": "single",
        "font": "sans",
        "accent": "#1e3a8a",
        "header_align": "left",
        "header_style": "band",
        "heading_style": "rule",
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "WORK EXPERIENCE", "INTERNSHIPS", "PROJECTS",
            "TECHNICAL SKILLS", "EDUCATION", "CERTIFICATIONS", "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Fresh": {
        "category": "Modern",
        "description": "Friendly sky-blue accents with tinted section headings that are easy to scan.",
        "best_for": "Freshers and students · internships · campus placements",
        "layout": "single",
        "font": "sans",
        "accent": "#0369a1",
        "header_align": "left",
        "heading_style": "tint",
        "header_rule": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "EDUCATION", "TECHNICAL SKILLS", "PROJECTS",
            "INTERNSHIPS", "WORK EXPERIENCE", "CERTIFICATIONS", "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Elegant": {
        "category": "Formal",
        "description": "Serif type, a centred name in capitals and refined small-caps headings in burgundy.",
        "best_for": "Teaching · law · research · humanities and formal applications",
        "layout": "single",
        "font": "serif",
        "accent": "#9f1239",
        "header_align": "center",
        "heading_style": "caps",
        "name_upper": True,
        "header_rule": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "EDUCATION", "WORK EXPERIENCE", "INTERNSHIPS",
            "PROJECTS", "TECHNICAL SKILLS", "CERTIFICATIONS", "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
    "Creative": {
        "category": "Creative",
        "description": "Warm coral header band and tinted headings for a confident, memorable look.",
        "best_for": "Marketing · design · media · customer-facing roles",
        "layout": "single",
        "font": "sans",
        "accent": "#c2410c",
        "header_align": "left",
        "header_style": "band",
        "heading_style": "tint",
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "WORK EXPERIENCE", "INTERNSHIPS", "PROJECTS",
            "TECHNICAL SKILLS", "ACHIEVEMENTS", "EDUCATION", "CERTIFICATIONS", "LANGUAGES",
        ],
    },
    "Corporate": {
        "category": "Simple",
        "description": "Slate-grey, name in capitals and side-bar headings. Understated and business-like.",
        "best_for": "Banking · consulting · operations · IT services companies",
        "layout": "single",
        "font": "sans",
        "accent": "#334155",
        "header_align": "left",
        "heading_style": "bar",
        "name_upper": True,
        "name_ink": True,
        "header_rule": True,
        "ats": "Excellent",
        "section_order": [
            "PROFESSIONAL SUMMARY", "WORK EXPERIENCE", "INTERNSHIPS", "TECHNICAL SKILLS",
            "PROJECTS", "EDUCATION", "CERTIFICATIONS", "ACHIEVEMENTS", "LANGUAGES",
        ],
    },
}


TEMPLATE_CATEGORIES = ["Simple", "Modern", "Creative", "Formal"]


# Theme colours offered in the colour picker. All pass WCAG AA
# contrast (4.5:1 or better) as text on white paper.
COLOR_THEMES = {
    "Navy": "#1e3a8a",
    "Indigo": "#4f46e5",
    "Teal": "#0f766e",
    "Forest": "#166534",
    "Burgundy": "#9f1239",
    "Coral": "#c2410c",
    "Charcoal": "#111827",
}


def resolve_template(name, accent=None):
    """
    Template definition with an optional accent colour override.
    Returns a copy, so the shared definitions are never modified.
    """

    template = dict(get_template(name))

    if accent and str(accent).startswith("#") and len(str(accent)) == 7:
        template["accent"] = accent

    return template


def tint(hex_colour, strength=0.1):
    """A light tint of a colour (strength 0-1), for tinted heading strips."""

    value = str(hex_colour).lstrip("#")
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    mix = lambda c: int(round(255 - (255 - c) * strength))
    return "#{:02x}{:02x}{:02x}".format(mix(r), mix(g), mix(b))


def theme_name_for(accent):
    for name, value in COLOR_THEMES.items():
        if value.lower() == str(accent or "").lower():
            return name
    return None


SECTION_LABELS = {
    "PROFESSIONAL SUMMARY": "Summary",
    "TECHNICAL SKILLS": "Skills",
    "WORK EXPERIENCE": "Experience",
    "INTERNSHIPS": "Internships",
    "PROJECTS": "Projects",
    "EDUCATION": "Education",
    "CERTIFICATIONS": "Certifications",
    "ACHIEVEMENTS": "Achievements",
    "LANGUAGES": "Languages",
}


def get_template(name):
    """Return a template definition, falling back to the default."""

    return TEMPLATES.get(name) or TEMPLATES[DEFAULT_TEMPLATE]


def section_label(title):
    """Readable heading for a canonical section name."""

    return SECTION_LABELS.get(title, title.title())


def arrange_sections(document, template_name):
    """
    Order a document's sections for a template.

    Returns (main_sections, sidebar_sections). Sidebar is empty for
    single-column templates. No section is ever dropped.
    """

    template = get_template(template_name)
    order = template.get("section_order", [])
    sidebar_names = template.get("sidebar", []) if template["layout"] == "sidebar" else []

    def rank(section):
        title = section["title"]
        return order.index(title) if title in order else len(order)

    sections = sorted(document["sections"], key=rank)

    main = [s for s in sections if s["title"] not in sidebar_names]
    sidebar = [s for s in sections if s["title"] in sidebar_names]

    sidebar.sort(key=lambda s: sidebar_names.index(s["title"]))

    return main, sidebar
