"""Helpers shared by every download."""

import re


def safe_filename(*parts, extension, max_length=60):
    """
    Build a short, safe file name such as "Jane_Doe_Resume_Modern.pdf".

    Keeps letters, digits, hyphens and underscores, so the name works
    on Windows, macOS and email attachments.
    """

    text = "_".join(str(part) for part in parts if str(part or "").strip())
    text = re.sub(r"[^\w\-]+", "_", text, flags=re.UNICODE)
    text = re.sub(r"_+", "_", text).strip("_")[:max_length].rstrip("_")

    return f"{text or 'ResumeAI'}.{extension.lstrip('.')}"
