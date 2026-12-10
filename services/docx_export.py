"""
Word (.docx) export for resumes and cover letters (python-docx).

- Uses Calibri / Cambria, built into Microsoft Word; the PDF uses
  their metric-compatible open fonts, so both files look alike.
- Real Word structure: paragraphs, bullet lists, tab-aligned dates
  and clickable links, so users can keep editing in Word.
- The two-column Modern template uses a borderless table, the
  standard way to build sidebars in Word.
"""

import io
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from services.resume_document import contact_link, display_contact
from services.template_registry import arrange_sections, resolve_template, section_label, tint


FONTS = {"sans": "Calibri", "serif": "Cambria"}

INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)

_INLINE = re.compile(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)\s]+\)|(?<![*\w])\*(?!\s).+?(?<!\s)\*(?![*\w]))")


def _rgb(hex_colour):
    value = hex_colour.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


# ---------------------------------------------------------------
# Low-level helpers
# ---------------------------------------------------------------

def _set_cell_shading(cell, hex_colour):
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_colour.lstrip("#"))
    cell._tc.get_or_add_tcPr().append(shading)


def _remove_table_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    table._tbl.tblPr.append(borders)


# Elements that must come after <w:pBdr> / <w:shd> inside <w:pPr>
# (OOXML schema order), so Word opens the file without repairs.
_AFTER_PBDR = (
    "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
    "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
    "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
    "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
    "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange",
)
_AFTER_SHD = _AFTER_PBDR[1:]
_EDGE_ORDER = ("top", "left", "bottom", "right")


def _paragraph_border(paragraph, colour, side="bottom", size=6, space=1):
    """Add a line on one side of a paragraph (heading rules, side bars, boxes)."""

    properties = paragraph._p.get_or_add_pPr()
    borders = properties.find(qn("w:pBdr"))

    if borders is None:
        borders = OxmlElement("w:pBdr")
        properties.insert_element_before(borders, *_AFTER_PBDR)

    existing = borders.find(qn(f"w:{side}"))
    if existing is not None:
        borders.remove(existing)

    edge = OxmlElement(f"w:{side}")
    edge.set(qn("w:val"), "single")
    edge.set(qn("w:sz"), str(size))
    edge.set(qn("w:space"), str(space))
    edge.set(qn("w:color"), colour.lstrip("#"))

    # Keep edges in schema order: top, left, bottom, right.
    later = [borders.find(qn(f"w:{name}")) for name in _EDGE_ORDER[_EDGE_ORDER.index(side) + 1:]]
    later = [element for element in later if element is not None]

    if later:
        later[0].addprevious(edge)
    else:
        borders.append(edge)


def _shade(paragraph, hex_colour):
    """Fill a paragraph's background (header band, tinted headings)."""

    properties = paragraph._p.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_colour.lstrip("#"))
    properties.insert_element_before(shading, *_AFTER_SHD)


def _box(paragraph, colour, space=6):
    """Same-coloured border on all sides: inner padding for a shaded band."""

    for side in _EDGE_ORDER:
        _paragraph_border(paragraph, colour, side=side, size=4, space=space)


def _spacing(paragraph, before=0, after=0, line=1.08):
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def _run(paragraph, text, bold=False, italic=False, size=None, colour=None, font=None):
    run = paragraph.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if colour is not None:
        run.font.color.rgb = colour
    if font:
        run.font.name = font
    return run


def _hyperlink(paragraph, url, text, colour=INK, size=None):
    """Insert a clickable hyperlink run."""

    part = paragraph.part
    rel_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )

    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), rel_id)

    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")

    color = OxmlElement("w:color")
    color.set(qn("w:val"), str(colour))
    props.append(color)

    if size:
        size_el = OxmlElement("w:sz")
        size_el.set(qn("w:val"), str(int(size * 2)))
        props.append(size_el)

    run.append(props)
    text_el = OxmlElement("w:t")
    text_el.text = text
    text_el.set(qn("xml:space"), "preserve")
    run.append(text_el)
    link.append(run)
    paragraph._p.append(link)


def _inline(paragraph, text, size=None, colour=INK):
    """Write inline Markdown (**bold**, *italic*, [text](url)) as runs."""

    for part in _INLINE.split(str(text or "")):
        if not part:
            continue

        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            _run(paragraph, part[2:-2], bold=True, size=size, colour=colour)

        elif part.startswith("[") and "](" in part:
            label, url = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", part).groups()
            _hyperlink(paragraph, url if url.startswith("http") else f"https://{url}", label, colour, size)

        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            _run(paragraph, part[1:-1], italic=True, size=size, colour=colour)

        else:
            _run(paragraph, part, size=size, colour=colour)


def _bullet(container, text, size):
    paragraph = container.add_paragraph(style="List Bullet")
    _spacing(paragraph, 0, 1)
    paragraph.paragraph_format.left_indent = Mm(5)
    _inline(paragraph, text, size)
    return paragraph


# ---------------------------------------------------------------
# Resume
# ---------------------------------------------------------------

def _heading(container, title, template):

    accent = template["accent"]
    style = template["heading_style"]
    label = section_label(title).upper()

    paragraph = container.add_paragraph()
    _spacing(paragraph, 9, 3)
    paragraph.paragraph_format.keep_with_next = True

    if style == "plain":
        _run(paragraph, " ".join(label), bold=True, size=10, colour=_rgb("#111827"))
        return

    if style == "tint":
        _run(paragraph, label, bold=True, size=10.5, colour=_rgb(accent))
        _shade(paragraph, tint(accent, 0.1))
        _paragraph_border(paragraph, accent, side="left", size=18, space=4)
        _paragraph_border(paragraph, tint(accent, 0.1), side="top", size=4, space=1)
        _paragraph_border(paragraph, tint(accent, 0.1), side="bottom", size=4, space=1)
        return

    _run(paragraph, label, bold=True, size=10.5, colour=_rgb(accent))

    if style == "bar":
        paragraph.paragraph_format.left_indent = Mm(2)
        _paragraph_border(paragraph, accent, side="left", size=18, space=5)
    else:
        _paragraph_border(paragraph, accent, side="bottom", size=6 if style == "rule" else 4)


def _entry(container, block, width_mm, compact=False):

    title = container.add_paragraph()
    _spacing(title, 3, 0)
    title.paragraph_format.keep_with_next = True

    _run(title, block["title"], bold=True, size=10 if not compact else 9.5, colour=_rgb("#111827"))

    if block["date"]:
        if compact:
            date = container.add_paragraph()
            _spacing(date, 0, 0)
            _run(date, block["date"], italic=True, size=9, colour=MUTED)
        else:
            title.paragraph_format.tab_stops.add_tab_stop(Mm(width_mm), WD_TAB_ALIGNMENT.RIGHT)
            _run(title, "\t" + block["date"], size=9.5, colour=MUTED)

    if block["subtitle"]:
        sub = container.add_paragraph()
        _spacing(sub, 0, 1)
        sub.paragraph_format.keep_with_next = bool(block["bullets"])
        _run(sub, block["subtitle"], italic=True, size=9.5, colour=MUTED)

    for line in block["lines"]:
        paragraph = container.add_paragraph()
        _spacing(paragraph, 0, 1)
        _inline(paragraph, line, 10)

    for bullet in block["bullets"]:
        _bullet(container, bullet, 9.5 if compact else 10)


def _section(container, section, template, width_mm, compact=False):

    _heading(container, section["title"], template)

    for block in section["items"]:
        kind = block["type"]

        if kind == "entry":
            _entry(container, block, width_mm, compact)

        elif kind == "skill":
            paragraph = container.add_paragraph()
            _spacing(paragraph, 0, 2)
            if compact:
                _run(paragraph, block["label"], bold=True, size=9.5, colour=_rgb("#111827"))
                value = container.add_paragraph()
                _spacing(value, 0, 3)
                _inline(value, block["value"], 9.5)
            else:
                _run(paragraph, f"{block['label']}: ", bold=True, size=10, colour=_rgb("#111827"))
                _inline(paragraph, block["value"], 10)

        elif kind == "bullet":
            if compact:
                paragraph = container.add_paragraph()
                _spacing(paragraph, 0, 1)
                _inline(paragraph, block["text"], 9.5)
            else:
                _bullet(container, block["text"], 10)

        else:
            paragraph = container.add_paragraph()
            _spacing(paragraph, 0, 2)
            _inline(paragraph, block["text"], 10)


def _base_document(template, margins_mm=16):

    doc = Document()

    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.left_margin = section.right_margin = Mm(margins_mm)
        section.top_margin = Mm(14)
        section.bottom_margin = Mm(14)

    normal = doc.styles["Normal"]
    normal.font.name = FONTS[template["font"]]
    normal.font.size = Pt(10)
    normal.font.color.rgb = INK
    # East-Asian font slot, so Word does not substitute another font.
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONTS[template["font"]])

    return doc


def _header(doc, document, template):

    accent = template["accent"]
    center = template["header_align"] == "center"
    minimal = template["heading_style"] == "plain" and center
    band = template.get("header_style") == "band"

    white = RGBColor(0xFF, 0xFF, 0xFF)
    name_colour = white if band else _rgb("#111827" if (template.get("name_ink") or minimal) else accent)
    contact_colour = white if band else MUTED

    name = doc.add_paragraph()
    _spacing(name, 0, 0 if band else 2)
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    text = document["name"].upper() if template.get("name_upper") else document["name"]
    _run(name, text, bold=True, size=22, colour=name_colour)

    contact = doc.add_paragraph()
    _spacing(contact, 0, 10 if band else 6)
    contact.alignment = name.alignment

    for index, item in enumerate(document["contact"]):
        if index:
            _run(contact, "  |  ", size=9, colour=contact_colour)

        url = contact_link(item)
        label = display_contact(item)

        if url:
            _hyperlink(contact, url, label, contact_colour, size=9)
        else:
            _run(contact, label, size=9, colour=contact_colour)

    if band:
        # Name and contact share one shaded, padded box: an accent band.
        for paragraph in (name, contact):
            _shade(paragraph, accent)
            _box(paragraph, accent, space=6)
        return

    if template.get("header_rule"):
        _paragraph_border(contact, accent, side="bottom", size=12, space=4)


def build_resume_docx(document, template_name, accent=None):
    """Render a resume document to .docx bytes."""

    template = resolve_template(template_name, accent)
    doc = _base_document(template)

    doc.core_properties.title = f"{document['name']} - Resume"
    doc.core_properties.author = document["name"]
    doc.core_properties.subject = "Resume"
    doc.core_properties.comments = "Created with ResumeAI"

    _header(doc, document, template)

    main, sidebar = arrange_sections(document, template_name)
    content_width = 210 - 2 * 16

    if template["layout"] == "sidebar":
        table = doc.add_table(rows=1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        _remove_table_borders(table)

        side_width, main_width = 58, content_width - 58
        left, right = table.rows[0].cells
        left.width, right.width = Mm(side_width), Mm(main_width)

        tint = template["accent"].lstrip("#")
        # Light tint of the accent for the sidebar background.
        r, g, b = (int(tint[i:i + 2], 16) for i in (0, 2, 4))
        light = "#{:02x}{:02x}{:02x}".format(*(int(255 - (255 - c) * 0.08) for c in (r, g, b)))
        _set_cell_shading(left, light)

        left.paragraphs[0].text = ""
        right.paragraphs[0].text = ""

        for section in sidebar:
            _section(left, section, template, side_width - 6, compact=True)

        for section in main:
            _section(right, section, template, main_width - 4)

    else:
        for section in main:
            _section(doc, section, template, content_width)

    buffer = io.BytesIO()
    doc.save(buffer)

    return buffer.getvalue()


# ---------------------------------------------------------------
# Cover letter
# ---------------------------------------------------------------

def build_cover_letter_docx(markdown_text, template_name="Professional", name="", accent=None):
    """Render a cover letter (Markdown) to .docx bytes matching the resume style."""

    blocks = [b for b in re.split(r"\n\s*\n", (markdown_text or "").strip()) if b.strip()]

    if not blocks:
        raise ValueError("The cover letter is empty.")

    template = resolve_template(template_name, accent)
    doc = _base_document(template, margins_mm=22)

    doc.core_properties.title = f"{name} - Cover Letter".strip(" -")
    doc.core_properties.author = name
    doc.core_properties.comments = "Created with ResumeAI"

    for index, block in enumerate(blocks):
        lines = [re.sub(r"^#+\s*", "", line.rstrip()) for line in block.splitlines() if line.strip()]

        if index == 0 and name and lines and name.lower() in re.sub(r"[*_]", "", lines[0]).lower():
            heading = doc.add_paragraph()
            _spacing(heading, 0, 2)
            _run(heading, re.sub(r"[*_]", "", lines[0]).strip(), bold=True, size=18, colour=_rgb(template["accent"]))

            details = doc.add_paragraph()
            _spacing(details, 0, 12)
            for i, line in enumerate(lines[1:]):
                if i:
                    details.add_run().add_break()
                _inline(details, line.strip(), 9.5, MUTED)
            _paragraph_border(details, template["accent"], side="bottom", size=8, space=6)
            continue

        paragraph = doc.add_paragraph()
        _spacing(paragraph, 0, 9, 1.15)

        for i, line in enumerate(lines):
            if i:
                paragraph.add_run().add_break()
            _inline(paragraph, line.strip(), 10.5)

    buffer = io.BytesIO()
    doc.save(buffer)

    return buffer.getvalue()


# ---------------------------------------------------------------
# Plain text (ATS-safe)
# ---------------------------------------------------------------

def build_resume_text(document):
    """
    Plain-text resume for pasting into online application forms,
    where formatting is stripped anyway.
    """

    def plain(text):
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(text or ""))
        return re.sub(r"(\*\*|\*)", "", text).strip()

    lines = [document["name"].upper(), " | ".join(display_contact(c) for c in document["contact"]), ""]

    for section in document["sections"]:
        lines.append(section_label(section["title"]).upper())
        lines.append("-" * len(section_label(section["title"])))

        for block in section["items"]:
            kind = block["type"]

            if kind == "entry":
                head = block["title"] + (f" | {block['subtitle']}" if block["subtitle"] else "")
                lines.append(head + (f" | {block['date']}" if block["date"] else ""))
                lines.extend(plain(line) for line in block["lines"])
                lines.extend(f"- {plain(b)}" for b in block["bullets"])
            elif kind == "skill":
                lines.append(f"{block['label']}: {plain(block['value'])}")
            elif kind == "bullet":
                lines.append(f"- {plain(block['text'])}")
            else:
                lines.append(plain(block["text"]))

        lines.append("")

    return "\n".join(lines).strip() + "\n"
