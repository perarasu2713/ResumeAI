"""
Job description keyword highlighter (Jobscan-style).

Marks every found keyword in green and every missing keyword in
amber inside the job description, so the user sees exactly where
each requirement comes from. Returns escaped, safe HTML.
"""

import re
from html import escape


FOUND_STYLE = "background:#dff6f2; color:#0b7d71; border-radius:4px; padding:0 3px; font-weight:600;"
MISSING_STYLE = "background:#fff1d6; color:#9a5b00; border-radius:4px; padding:0 3px; font-weight:600;"


def keyword_spans(text, found, missing):
    """
    Return non-overlapping (start, end, status) spans, longest keywords
    first so "machine learning" wins over "learning".
    """

    keywords = [(k.strip(), "found") for k in (found or []) if str(k).strip()]
    keywords += [(k.strip(), "missing") for k in (missing or []) if str(k).strip()]
    keywords.sort(key=lambda item: len(item[0]), reverse=True)

    taken = [False] * len(text)
    spans = []

    for keyword, status in keywords:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(keyword) + r"(?![A-Za-z0-9])"

        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            start, end = match.span()

            if any(taken[start:end]):
                continue

            for index in range(start, end):
                taken[index] = True

            spans.append((start, end, status))

    return sorted(spans)


def highlight_html(text, found, missing):
    """Escaped HTML of the text with keyword marks."""

    text = text or ""
    parts, cursor = [], 0

    for start, end, status in keyword_spans(text, found, missing):
        style = FOUND_STYLE if status == "found" else MISSING_STYLE
        parts.append(escape(text[cursor:start]))
        parts.append(f'<mark class="rai-kw-{status}" style="{style}">{escape(text[start:end])}</mark>')
        cursor = end

    parts.append(escape(text[cursor:]))

    return "".join(parts).replace("\n", "<br>")
