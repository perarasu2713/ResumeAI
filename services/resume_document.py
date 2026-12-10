"""
Structured resume document model.

Converts the generated resume Markdown into a format-neutral
structure. Every template (HTML preview, PDF and Word) renders
from this one model, so content is identical in every format:
only the design changes.

Document:
    {
      "name": str,
      "contact": [str, ...],
      "sections": [{"title": str, "items": [block, ...]}, ...]
    }

Blocks:
    {"type": "entry", "title", "subtitle", "date", "bullets": [], "lines": []}
    {"type": "skill", "label", "value"}
    {"type": "bullet", "text"}
    {"type": "text", "text"}

Inline Markdown (**bold**, *italic*, [text](url)) is kept in the
strings; each renderer converts it with inline_to_markup().
"""

import re
from html import escape

from services.template_service import get_template_sections, parse_resume_markdown


_DATE = re.compile(
    r"((19|20)\d{2}|present|current|expected)",
    re.IGNORECASE,
)

# A skill row needs a colon: "**Languages:** Python" or "**Languages**: Python".
_SKILL = re.compile(r"^\*\*([^*]+?):\*\*\s*(.+)$|^\*\*([^*]+?)\*\*:\s*(.+)$")

_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")


def _match_skill(text):
    """Return (label, value) for a 'Label: value' row, else None."""

    match = _SKILL.match(text.strip())

    if not match:
        return None

    label = match.group(1) or match.group(3)
    value = match.group(2) or match.group(4)

    return label.strip(), value.strip()


def display_contact(item):
    """Show links without https:// or www. (the PDF link keeps them)."""

    return re.sub(r"^(https?://)?(www\.)?", "", item.strip()).rstrip("/")


def _strip_markup(text):
    """Remove Markdown emphasis characters for plain-text fields."""

    text = _LINK.sub(r"\1", text)

    return re.sub(r"(\*\*|__|\*|_)(.+?)\1", r"\2", text).strip()


def _looks_like_date(text):

    plain = _strip_markup(text)

    return bool(_DATE.search(plain)) and len(plain) <= 40


def _parse_entry_heading(line):
    """
    Split "**Title** | Company | Jun 2025 - Aug 2025" into
    title, subtitle and date.
    """

    parts = [part.strip() for part in line.split("|") if part.strip()]

    title = _strip_markup(parts[0]) if parts else ""
    rest = parts[1:]

    date = ""

    if rest and _looks_like_date(rest[-1]):
        date = _strip_markup(rest.pop())

    subtitle = " · ".join(_strip_markup(part) for part in rest)

    return {
        "type": "entry",
        "title": title,
        "subtitle": subtitle,
        "date": date,
        "bullets": [],
        "lines": [],
    }


def _is_entry_heading(line):
    """A bold line that is not a 'Label: value' skill row."""

    stripped = line.strip()

    if not stripped.startswith("**"):
        return False

    if _match_skill(stripped) and "|" not in stripped:
        return False

    return True


def parse_section_blocks(content):
    """Convert one section's Markdown into a list of blocks."""

    blocks = []
    current_entry = None

    for raw_line in content.splitlines():

        line = raw_line.strip()

        if not line:
            continue

        bullet = re.match(r"^[-*•]\s+(.*)$", line)

        if bullet:
            text = bullet.group(1).strip()
            skill = _match_skill(text)

            if skill and current_entry is None and "|" not in text:
                blocks.append({
                    "type": "skill",
                    "label": _strip_markup(skill[0]),
                    "value": skill[1],
                })
            elif current_entry is None and text.startswith("**") and "|" in text:
                # "- **Python for Everybody** | Coursera | 2025" is a
                # compact entry (certification, award), not a skill.
                blocks.append(_parse_entry_heading(text))
            elif current_entry is not None:
                current_entry["bullets"].append(text)
            else:
                blocks.append({"type": "bullet", "text": text})

            continue

        if _is_entry_heading(line):
            current_entry = _parse_entry_heading(line)
            blocks.append(current_entry)
            continue

        skill = _match_skill(line)

        if skill and current_entry is None:
            blocks.append({
                "type": "skill",
                "label": _strip_markup(skill[0]),
                "value": skill[1],
            })
            continue

        if current_entry is not None:
            current_entry["lines"].append(line)
        else:
            blocks.append({"type": "text", "text": line})

    return blocks


def build_resume_document(resume_markdown):
    """Parse resume Markdown into the structured document model."""

    parsed = parse_resume_markdown(resume_markdown)

    contact = [
        _strip_markup(item)
        for item in re.split(r"\s+\|\s+|\s*\|\s*", parsed.get("contact", ""))
        if _strip_markup(item)
    ]

    sections = [
        {
            "title": section["title"],
            "items": parse_section_blocks(section["content"]),
        }
        for section in get_template_sections(parsed)
    ]

    return {
        "name": _strip_markup(parsed["name"]),
        "contact": contact,
        "sections": [section for section in sections if section["items"]],
    }


def document_text(document):
    """All visible text in reading order (used to verify exports)."""

    parts = [document["name"], *document["contact"]]

    for section in document["sections"]:
        parts.append(section["title"])

        for block in section["items"]:
            if block["type"] == "entry":
                parts.extend([block["title"], block["subtitle"], block["date"]])
                parts.extend(_strip_markup(b) for b in block["bullets"])
                parts.extend(_strip_markup(line) for line in block["lines"])
            elif block["type"] == "skill":
                parts.extend([block["label"], _strip_markup(block["value"])])
            else:
                parts.append(_strip_markup(block["text"]))

    return [part for part in parts if part]


def inline_to_markup(text):
    """
    Convert inline Markdown to safe HTML-style markup understood by
    both browsers and ReportLab: <b>, <i> and <a href>.
    """

    text = escape(str(text or ""), quote=False)

    def link(match):
        label, url = match.group(1), match.group(2)
        if not re.match(r"^https?://", url):
            url = "https://" + url
        return f'<a href="{escape(url)}">{label}</a>'

    text = _LINK.sub(link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<i>\1</i>", text)

    return text


def contact_link(item):
    """Return a URL for contact items that are links or emails, else ''."""

    item = item.strip()

    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", item):
        return f"mailto:{item}"

    if re.match(r"^(https?://)?(www\.)?[\w-]+(\.[\w-]+)+(/\S*)?$", item) and "." in item and " " not in item:
        return item if item.startswith("http") else f"https://{item}"

    return ""
