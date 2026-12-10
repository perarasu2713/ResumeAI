"""
PDF export for resumes and cover letters (ReportLab).

- Embeds open-licence fonts (Carlito / Caladea) so documents look
  the same on every computer and support typographic characters.
- Real, selectable text: ATS systems can read every word.
- Platypus flowables handle page breaks; headings are kept with
  their first entry so a section never starts at a page bottom.
- Characters missing from the font are replaced with safe
  equivalents instead of printing empty boxes.
"""

import io
import re
import unicodedata
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Frame,
    FrameBreak,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import HRFlowable

from services.resume_document import contact_link, display_contact, inline_to_markup
from services.template_registry import tint, arrange_sections, resolve_template, section_label


FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

FONT_FILES = {
    "sans": ("Carlito", "Carlito"),
    "serif": ("Caladea", "Caladea"),
}

_registered = {}


# ---------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------

def _register_family(kind):
    """
    Register a bundled font family once. Returns the font names
    (regular, bold, italic, bold_italic) and the set of supported
    characters. Falls back to Helvetica/Times if files are missing.
    """

    if kind in _registered:
        return _registered[kind]

    family, prefix = FONT_FILES[kind]
    files = {
        "regular": FONT_DIR / f"{prefix}-Regular.ttf",
        "bold": FONT_DIR / f"{prefix}-Bold.ttf",
        "italic": FONT_DIR / f"{prefix}-Italic.ttf",
        "bold_italic": FONT_DIR / f"{prefix}-BoldItalic.ttf",
    }

    try:
        names = {}

        for style, path in files.items():
            name = f"{family}-{style}"
            font = TTFont(name, str(path))
            pdfmetrics.registerFont(font)
            names[style] = name

        pdfmetrics.registerFontFamily(
            family,
            normal=names["regular"],
            bold=names["bold"],
            italic=names["italic"],
            boldItalic=names["bold_italic"],
        )

        supported = set(pdfmetrics.getFont(names["regular"]).face.charToGlyph.keys())
        result = (names, supported)

    except Exception:
        base = "Helvetica" if kind == "sans" else "Times"
        names = {
            "regular": base if base == "Helvetica" else "Times-Roman",
            "bold": f"{base}-Bold",
            "italic": f"{base}-Oblique" if base == "Helvetica" else "Times-Italic",
            "bold_italic": f"{base}-BoldOblique" if base == "Helvetica" else "Times-BoldItalic",
        }
        supported = set(range(32, 127)) | {ord(c) for c in "’‘“”–—•·é"}
        result = (names, supported)

    _registered[kind] = result

    return result


_REPLACEMENTS = {
    "₹": "Rs.", "→": "->", "←": "<-", "✓": "", "✔": "", "★": "*",
    " ": " ", "​": "",
}


def make_safe(text, supported):
    """Replace characters the font cannot draw with readable equivalents."""

    output = []

    for char in str(text or ""):

        if ord(char) in supported or char in "\n\t":
            output.append(char)
            continue

        if char in _REPLACEMENTS:
            output.append(_REPLACEMENTS[char])
            continue

        decomposed = unicodedata.normalize("NFKD", char)
        ascii_only = "".join(c for c in decomposed if ord(c) < 128)
        output.append(ascii_only or "?")

    return "".join(output)


# ---------------------------------------------------------------
# Styles
# ---------------------------------------------------------------

def _styles(template, names, scale=1.0):
    """
    Paragraph styles for a template. "scale" (0.9 to 1.0) tightens
    type and spacing for the smart one-page fit.
    """

    k = scale
    accent = colors.HexColor(template["accent"])
    ink = colors.HexColor("#1f2937")
    muted = colors.HexColor("#4b5563")
    center = template["header_align"] == "center"
    minimal = template["heading_style"] == "plain" and template["header_align"] == "center"
    band = template.get("header_style") == "band"
    name_colour = (
        colors.white if band
        else colors.HexColor("#111827") if (template.get("name_ink") or minimal)
        else accent
    )

    base = dict(fontName=names["regular"], fontSize=10 * k, leading=13.2 * k, textColor=ink)

    return {
        "accent": accent,
        "gap": 4.5 * k,
        "name": ParagraphStyle(
            "name", fontName=names["bold"], fontSize=22 * k, leading=26 * k,
            textColor=name_colour,
            alignment=TA_CENTER if center else TA_LEFT,
        ),
        "contact": ParagraphStyle(
            "contact", fontName=names["regular"], fontSize=9 * k, leading=12 * k,
            textColor=colors.white if band else muted, alignment=TA_CENTER if center else TA_LEFT, spaceBefore=2,
        ),
        "tint": colors.HexColor(tint(template["accent"], 0.1)),
        "heading": ParagraphStyle(
            "heading", fontName=names["bold"], fontSize=10.5 * k, leading=13 * k,
            textColor=accent, spaceBefore=9 * k, spaceAfter=3 * k,
        ),
        "body": ParagraphStyle("body", **base),
        "bullet": ParagraphStyle(
            "bullet", **base, leftIndent=11, bulletIndent=2, spaceBefore=1.2 * k,
        ),
        "entry_title": ParagraphStyle("entry_title", fontName=names["bold"], fontSize=10 * k, leading=13 * k, textColor=colors.HexColor("#111827")),
        "date": ParagraphStyle("date", fontName=names["regular"], fontSize=9.2 * k, leading=13 * k, textColor=muted, alignment=TA_RIGHT),
        "sub": ParagraphStyle("sub", fontName=names["italic"], fontSize=9.4 * k, leading=12 * k, textColor=muted),
        "side_body": ParagraphStyle("side_body", fontName=names["regular"], fontSize=9.2 * k, leading=12 * k, textColor=ink),
        "side_title": ParagraphStyle("side_title", fontName=names["bold"], fontSize=9.4 * k, leading=12 * k, textColor=colors.HexColor("#111827"), spaceBefore=3 * k),
    }


# ---------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------

def _p(text, style, supported, markup=True):
    """Paragraph from inline Markdown (markup=True) or plain text."""

    if markup:
        content = inline_to_markup(make_safe(text, supported))
    else:
        from html import escape
        content = escape(make_safe(text, supported), quote=False)

    content = content.replace('<a href=', '<a color="#1f2937" href=')

    return Paragraph(content, style)


def _heading(title, template, styles, supported, width):

    label = section_label(title).upper()
    style = template["heading_style"]
    accent = styles["accent"]

    paragraph = _p(label, styles["heading"], supported, markup=False)

    if style == "bar":
        table = Table([["", paragraph]], colWidths=[2.2, width - 2.2], hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), accent),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("LEFTPADDING", (1, 0), (1, 0), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return [Spacer(1, 8), table, Spacer(1, 4)]

    if style == "tint":
        strip = ParagraphStyle("tint", parent=styles["heading"], spaceBefore=0, spaceAfter=0)
        table = Table([[_p(label, strip, supported, markup=False)]], colWidths=[width], hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), styles["tint"]),
            ("LINEBEFORE", (0, 0), (0, 0), 2.2, accent),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        return [Spacer(1, 8), table, Spacer(1, 4)]

    if style == "plain":
        plain = ParagraphStyle("plain", parent=styles["heading"], textColor=colors.HexColor("#111827"))
        return [_p(" ".join(label), plain, supported, markup=False), Spacer(1, 2)]

    rule = HRFlowable(width="100%", thickness=0.9 if style == "rule" else 0.6, color=accent, spaceBefore=0, spaceAfter=4)

    return [paragraph, rule]


def _entry(block, styles, supported, width, compact=False):

    flow = []

    if compact or not block["date"]:
        flow.append(_p(block["title"], styles["side_title" if compact else "entry_title"], supported, markup=False))
        if block["date"]:
            flow.append(_p(block["date"], styles["sub"], supported, markup=False))
    else:
        row = Table(
            [[_p(block["title"], styles["entry_title"], supported, markup=False),
              _p(block["date"], styles["date"], supported, markup=False)]],
            colWidths=[width * 0.72, width * 0.28],
            hAlign="LEFT",
        )
        row.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        flow.append(row)

    if block["subtitle"]:
        flow.append(_p(block["subtitle"], styles["sub"], supported, markup=False))

    for line in block["lines"]:
        flow.append(_p(line, styles["side_body" if compact else "body"], supported))

    for bullet in block["bullets"]:
        flow.append(Paragraph(
            inline_to_markup(make_safe(bullet, supported)),
            styles["bullet"],
            bulletText="•",
        ))

    flow.append(Spacer(1, styles["gap"]))

    # Start a new page instead of leaving an entry title stranded
    # at the bottom with its bullets on the next page.
    return [CondPageBreak(17 * mm), *flow]


def _section_flowables(section, template, styles, supported, width, compact=False):

    items = []

    for block in section["items"]:
        kind = block["type"]

        if kind == "entry":
            items.extend(_entry(block, styles, supported, width, compact))

        elif kind == "skill":
            if compact:
                items.append(_p(block["label"], styles["side_title"], supported, markup=False))
                items.append(_p(block["value"], styles["side_body"], supported))
                items.append(Spacer(1, 2))
            else:
                items.append(_p(f"**{block['label']}:** {block['value']}", styles["body"], supported))

        elif kind == "bullet":
            items.append(Paragraph(
                inline_to_markup(make_safe(block["text"], supported)),
                styles["side_body"] if compact else styles["bullet"],
                bulletText=None if compact else "•",
            ))

        else:
            items.append(_p(block["text"], styles["side_body" if compact else "body"], supported))

    heading = _heading(section["title"], template, styles, supported, width)

    # Never leave a heading alone at the bottom of a page: break
    # first if less than ~30 mm (heading plus a few lines) remains.
    return [CondPageBreak(30 * mm), *heading, *items]


def _header(document, styles, supported, template, width=None):

    band = template.get("header_style") == "band"
    link_colour = "#ffffff" if band else "#4b5563"
    contact_parts = []

    for item in document["contact"]:
        safe = make_safe(display_contact(item), supported)
        url = contact_link(item)
        from html import escape
        text = escape(safe, quote=False)
        contact_parts.append(f'<a href="{escape(url)}" color="{link_colour}">{text}</a>' if url else text)

    name = document["name"].upper() if template.get("name_upper") else document["name"]

    flow = [
        _p(name, styles["name"], supported, markup=False),
        Paragraph(" &nbsp;|&nbsp; ".join(contact_parts), styles["contact"]),
    ]

    if band:
        # Name and contact on a full-width accent band. Still real text, so ATS-readable.
        table = Table([[flow[0]], [flow[1]]], colWidths=[width or (A4[0] - 2 * MARGIN)], hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), styles["accent"]),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ("TOPPADDING", (0, 0), (0, 0), 12),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
            ("TOPPADDING", (0, 1), (0, 1), 1),
            ("BOTTOMPADDING", (0, 0), (0, 0), 1),
        ]))
        return [table, Spacer(1, 8)]

    if template.get("header_rule"):
        flow.append(HRFlowable(width="100%", thickness=1.6, color=styles["accent"], spaceBefore=6, spaceAfter=2))
    else:
        flow.append(Spacer(1, 6))

    return flow


def _footer(name, supported, font):

    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#9ca3af"))
        canvas.drawRightString(
            A4[0] - 16 * mm, 9 * mm,
            make_safe(f"{name}  ·  Page {doc.page}", supported),
        )
        canvas.restoreState()

    return draw


# ---------------------------------------------------------------
# Public API
# ---------------------------------------------------------------

MARGIN = 16 * mm


FIT_SCALES = (0.95, 0.9)


def page_count(pdf_bytes):
    from pypdf import PdfReader

    return len(PdfReader(io.BytesIO(pdf_bytes)).pages)


def build_resume_pdf(document, template_name, fit=True, accent=None):
    """
    Render a resume to PDF bytes.

    Smart fit: if the resume spills onto an extra page, try slightly
    tighter type and spacing (never below 9 pt body text) and keep the
    result only when it saves a page. Content is never removed.
    """

    pdf = _render_resume_pdf(document, template_name, 1.0, accent)

    if not fit:
        return pdf

    pages = page_count(pdf)

    if pages == 1:
        return pdf

    for scale in FIT_SCALES:
        candidate = _render_resume_pdf(document, template_name, scale, accent)

        if page_count(candidate) < pages:
            return candidate

    return pdf


def _render_resume_pdf(document, template_name, scale, accent=None):

    template = resolve_template(template_name, accent)
    names, supported = _register_family(template["font"])
    styles = _styles(template, names, scale)

    buffer = io.BytesIO()
    title = make_safe(f"{document['name']} - Resume", supported)

    main, sidebar = arrange_sections(document, template_name)

    page_width, page_height = A4
    content_width = page_width - 2 * MARGIN

    later_pages = _footer(document["name"], supported, names["regular"])

    if template["layout"] != "sidebar":

        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            leftMargin=MARGIN, rightMargin=MARGIN,
            topMargin=14 * mm, bottomMargin=15 * mm,
            title=title, author=make_safe(document["name"], supported),
            subject="Resume", creator="ResumeAI",
        )

        story = _header(document, styles, supported, template, content_width)

        for section in main:
            story.extend(_section_flowables(section, template, styles, supported, content_width))

        doc.build(story, onLaterPages=later_pages)

        return buffer.getvalue()

    # ---- Sidebar layout ----
    return _build_sidebar_pdf(
        buffer, document, template, template_name, styles, supported, names,
        main, sidebar, title,
    )


def _paginate(flowables, width, first_height, later_height):
    """
    Split flowables into page-sized chunks for a fixed-width column.

    Used for the sidebar, which must flow independently of the main
    column. Returns a list of flowable lists, one per page.
    """

    from reportlab.pdfgen.canvas import Canvas

    canvas = Canvas(io.BytesIO())
    pages = [[]]
    available = first_height
    queue = list(flowables)

    while queue:
        item = queue.pop(0)

        if isinstance(item, CondPageBreak):
            if available < item.height and pages[-1]:
                pages.append([])
                available = later_height
            continue

        _, height = item.wrapOn(canvas, width, available)
        height += item.getSpaceBefore() + item.getSpaceAfter()

        if height <= available:
            pages[-1].append(item)
            available -= height
            continue

        parts = item.split(width, available) if pages[-1] else []

        if len(parts) > 1:
            pages[-1].append(parts[0])
            queue[:0] = parts[1:]
        elif not pages[-1]:
            # Too tall even for an empty page: place it anyway.
            pages[-1].append(item)
            available = 0
            continue
        else:
            queue.insert(0, item)

        pages.append([])
        available = later_height

    return [page for page in pages if page]


def _build_sidebar_pdf(buffer, document, template, template_name, styles, supported, names, main, sidebar, title):

    page_width, page_height = A4
    content_width = page_width - 2 * MARGIN
    header_height = 30 * mm
    gutter = 7 * mm
    side_width = content_width * 0.32
    main_width = content_width - side_width - gutter
    top = page_height - 14 * mm
    bottom = 15 * mm

    first_body = top - header_height - bottom
    later_body = top - bottom

    side_flow = []
    for section in sidebar:
        side_flow.extend(_section_flowables(section, template, styles, supported, side_width - 8, compact=True))

    side_pages = _paginate(side_flow, side_width - 8, first_body - 6, later_body - 6)

    tint = colors.HexColor(template["accent"])
    footer = _footer(document["name"], supported, names["regular"])

    def draw_page(canvas, doc):
        index = doc.page - 1
        body_top = (top - header_height) if index == 0 else top

        canvas.saveState()
        canvas.setFillColor(tint)
        canvas.setFillAlpha(0.07)
        canvas.rect(0, 0, MARGIN + side_width, body_top + 2 * mm, stroke=0, fill=1)
        canvas.restoreState()

        if index < len(side_pages):
            frame = Frame(
                MARGIN, bottom, side_width, body_top - bottom,
                leftPadding=0, rightPadding=8, topPadding=4, bottomPadding=0,
                showBoundary=0,
            )
            frame.addFromList(list(side_pages[index]), canvas)

        if index > 0:
            footer(canvas, doc)

    def build(extra_pages):
        output = io.BytesIO()

        doc = BaseDocTemplate(
            output, pagesize=A4,
            leftMargin=MARGIN, rightMargin=MARGIN, topMargin=14 * mm, bottomMargin=bottom,
            title=title, author=make_safe(document["name"], supported),
            subject="Resume", creator="ResumeAI",
        )

        main_x = MARGIN + side_width + gutter

        doc.addPageTemplates([
            PageTemplate(
                id="first",
                frames=[
                    Frame(MARGIN, top - header_height, content_width, header_height, id="header",
                          leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
                    Frame(main_x, bottom, main_width, first_body, id="main",
                          leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
                ],
                onPage=draw_page,
            ),
            PageTemplate(
                id="later",
                frames=[Frame(main_x, bottom, main_width, later_body, id="main_later",
                              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
                onPage=draw_page,
            ),
        ])

        story = [NextPageTemplate("later")]
        story.extend(_header(document, styles, supported, template))
        story.append(FrameBreak())

        for section in main:
            story.extend(_section_flowables(section, template, styles, supported, main_width))

        # Ensure enough pages exist for a long sidebar.
        for _ in range(extra_pages):
            story.extend([PageBreak(), Spacer(1, 1)])

        doc.build(story)

        return output.getvalue(), doc.page

    pdf, page_count = build(0)

    if page_count < len(side_pages):
        pdf, _ = build(len(side_pages) - page_count)

    return pdf


def build_cover_letter_pdf(markdown_text, template_name="Professional", name="", accent=None):
    """
    Render a cover letter (Markdown) to PDF bytes, using the same
    fonts and colour as the chosen resume template so both
    documents match.
    """

    template = resolve_template(template_name, accent)
    names, supported = _register_family(template["font"])
    styles = _styles(template, names)

    body = ParagraphStyle("letter", parent=styles["body"], fontSize=10.5, leading=15, spaceAfter=9)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=22 * mm, rightMargin=22 * mm, topMargin=20 * mm, bottomMargin=18 * mm,
        title=make_safe(f"{name} - Cover Letter".strip(" -"), supported),
        author=make_safe(name, supported), subject="Cover letter", creator="ResumeAI",
    )

    story = []

    # Paragraphs are separated by blank lines; single line breaks
    # inside a block (addresses, sign-off) are kept.
    for index, block in enumerate(re.split(r"\n\s*\n", (markdown_text or "").strip())):

        lines = [line.rstrip() for line in block.splitlines() if line.strip()]

        if not lines:
            continue

        first = re.sub(r"[*_#]", "", lines[0]).strip()

        if index == 0 and name and name.lower() in first.lower():
            # Letterhead: name in the accent colour, contact lines and a rule,
            # matching the resume template.
            story.append(Paragraph(make_safe(first, supported), ParagraphStyle(
                "letter_name", parent=styles["name"], fontSize=18, leading=22, alignment=TA_LEFT,
            )))
            details = "<br/>".join(
                inline_to_markup(make_safe(line.strip(), supported)) for line in lines[1:]
            )
            if details:
                story.append(Paragraph(details, ParagraphStyle(
                    "letter_contact", parent=styles["contact"], alignment=TA_LEFT, leading=12.5,
                )))
            story.append(HRFlowable(width="100%", thickness=1.2, color=styles["accent"], spaceBefore=6, spaceAfter=12))
            continue

        markup = "<br/>".join(
            inline_to_markup(make_safe(re.sub(r"^#+\s*", "", line.strip()), supported))
            for line in lines
        )

        story.append(Paragraph(markup, body))

    if not story:
        raise ValueError("The cover letter is empty.")

    doc.build(story)

    return buffer.getvalue()
