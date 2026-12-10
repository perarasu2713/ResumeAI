"""
Resume version history (no AI).

Inspired by Teal and Kickresume, which keep several tailored
resumes: save the current resume and cover letter as a named
version, restore any version, compare two versions line by line,
and back everything up as a JSON file.
"""

import difflib
import json
import uuid
from datetime import datetime


MAX_VERSIONS = 20
FILE_TYPE = "resumeai-versions"


def new_version(name, resume="", cover_letter="", template="", accent=None, note="", now=None):

    if not (resume or "").strip() and not (cover_letter or "").strip():
        raise ValueError("There is no resume or cover letter to save yet.")

    now = now or datetime.now()

    return {
        "id": uuid.uuid4().hex[:8],
        "name": (name or "").strip() or f"Version {now:%d %b %H:%M}",
        "saved_at": now.strftime("%Y-%m-%d %H:%M"),
        "resume": resume or "",
        "cover_letter": cover_letter or "",
        "template": template or "",
        "accent": accent,
        "note": (note or "").strip(),
    }


def add_version(versions, version):
    """Newest first, keeping at most MAX_VERSIONS."""

    return [version, *versions][:MAX_VERSIONS]


def word_count(text):
    return len((text or "").split())


def diff_lines(old, new):
    """
    Line-level comparison. Returns a list of (status, line) where
    status is "same", "added" or "removed".
    """

    result = []
    old_lines = (old or "").splitlines()
    new_lines = (new or "").splitlines()

    for opcode, a1, a2, b1, b2 in difflib.SequenceMatcher(None, old_lines, new_lines).get_opcodes():
        if opcode == "equal":
            result.extend(("same", line) for line in old_lines[a1:a2])
        else:
            result.extend(("removed", line) for line in old_lines[a1:a2])
            result.extend(("added", line) for line in new_lines[b1:b2])

    return result


def diff_summary(diff):
    added = sum(1 for status, _ in diff if status == "added")
    removed = sum(1 for status, _ in diff if status == "removed")
    return {"added": added, "removed": removed}


def versions_to_json(versions):
    return json.dumps({"type": FILE_TYPE, "versions": versions}, indent=2, ensure_ascii=False)


def versions_from_json(text):

    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError) as error:
        raise ValueError("This file is not a ResumeAI versions file.") from error

    if not isinstance(data, dict) or data.get("type") != FILE_TYPE or not isinstance(data.get("versions"), list):
        raise ValueError("This file is not a ResumeAI versions file.")

    versions = []

    for item in data["versions"][:MAX_VERSIONS]:
        if isinstance(item, dict) and (item.get("resume") or item.get("cover_letter")):
            versions.append({
                "id": str(item.get("id") or uuid.uuid4().hex[:8]),
                "name": str(item.get("name") or "Imported version"),
                "saved_at": str(item.get("saved_at") or ""),
                "resume": str(item.get("resume") or ""),
                "cover_letter": str(item.get("cover_letter") or ""),
                "template": str(item.get("template") or ""),
                "accent": item.get("accent") if isinstance(item.get("accent"), str) else None,
                "note": str(item.get("note") or ""),
            })

    return versions
