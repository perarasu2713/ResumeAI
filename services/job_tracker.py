"""
Job application tracker (no AI).

Inspired by Teal and Jobscan trackers: one place to follow every
application through its stages, with follow-up reminders and CSV
export for Excel or Google Sheets.
"""

import csv
import io
import uuid
from datetime import date, datetime, timedelta, timezone


STAGES = ["Saved", "Applied", "Interview", "Offer", "Rejected"]

FIELDS = [
    "company", "title", "stage", "link", "location", "salary",
    "applied_on", "follow_up_on", "excitement", "notes", "job_description",
    "interview_on", "deadline",
]

FOLLOW_UP_DAYS = 7


def new_job(**values):
    """Create a job entry with defaults."""

    job = {field: "" for field in FIELDS}
    job["id"] = uuid.uuid4().hex[:8]
    job["stage"] = "Saved"
    job["excitement"] = 3
    job["created_on"] = date.today().isoformat()

    job.update({k: v for k, v in values.items() if k in FIELDS})

    return normalize_job(job)


def _iso(value):
    """Return an ISO date string, or "" if the value is not a date."""

    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")

    text = str(value or "").strip()

    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, pattern).date().isoformat()
        except ValueError:
            continue

    return ""


def normalize_job(job):
    """Clean values so imported or edited jobs are always valid."""

    job = dict(job)

    job["id"] = str(job.get("id") or uuid.uuid4().hex[:8])

    for field in FIELDS:
        job.setdefault(field, "")

    job["company"] = str(job["company"]).strip()
    job["title"] = str(job["title"]).strip()

    if job["stage"] not in STAGES:
        job["stage"] = "Saved"

    for field in ("applied_on", "follow_up_on", "interview_on", "deadline"):
        job[field] = _iso(job[field])

    try:
        job["excitement"] = max(1, min(5, int(job.get("excitement") or 3)))
    except (TypeError, ValueError):
        job["excitement"] = 3

    return job


def move_to_stage(job, stage, today=None):
    """
    Change stage. Moving to Applied records today's date and sets a
    follow-up one week later, if those are not already set.
    """

    if stage not in STAGES:
        raise ValueError(f"Unknown stage: {stage}")

    today = today or date.today()
    job = dict(job, stage=stage)

    if stage == "Applied":
        job["applied_on"] = job.get("applied_on") or today.isoformat()
        job["follow_up_on"] = job.get("follow_up_on") or (today + timedelta(days=FOLLOW_UP_DAYS)).isoformat()

    return job


def pipeline_counts(jobs):
    counts = {stage: 0 for stage in STAGES}

    for job in jobs:
        counts[job.get("stage", "Saved")] = counts.get(job.get("stage", "Saved"), 0) + 1

    return counts


def due_follow_ups(jobs, today=None):
    """Active applications whose follow-up date is today or earlier."""

    today = (today or date.today()).isoformat()

    return [
        job for job in jobs
        if job.get("stage") in {"Applied", "Interview"}
        and job.get("follow_up_on")
        and job["follow_up_on"] <= today
    ]


def response_rate(jobs):
    """Share of applications that reached Interview or Offer (percent)."""

    applied = [j for j in jobs if j.get("stage") != "Saved"]

    if not applied:
        return None

    positive = [j for j in applied if j.get("stage") in {"Interview", "Offer"}]

    return round(len(positive) / len(applied) * 100)


CSV_FIELDS = [
    "company", "title", "stage", "applied_on", "follow_up_on", "interview_on", "deadline",
    "excitement", "location", "salary", "link", "notes",
]


def to_csv(jobs):
    """CSV for Excel or Google Sheets."""

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS, extrasaction="ignore")
    writer.writeheader()

    for job in jobs:
        writer.writerow({field: job.get(field, "") for field in CSV_FIELDS})

    return buffer.getvalue()


def from_csv(text):
    """Import jobs from a CSV exported by ResumeAI (or a similar sheet)."""

    try:
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
    except csv.Error as error:
        raise ValueError("This file is not a valid CSV file.") from error

    if not reader.fieldnames or not {"company", "title"} <= {f.strip().lower() for f in reader.fieldnames}:
        raise ValueError("The CSV needs at least 'company' and 'title' columns.")

    jobs = []

    for row in rows:
        row = {str(k).strip().lower(): (v or "").strip() for k, v in row.items() if k}

        if row.get("company") or row.get("title"):
            jobs.append(new_job(**row))

    return jobs


# ---------------------------------------------------------------
# Calendar: interviews, deadlines and follow-ups (Huntr / Teal style)
# ---------------------------------------------------------------

EVENT_KINDS = {
    "interview_on": ("Interview", "🗣️"),
    "deadline": ("Application deadline", "⏳"),
    "follow_up_on": ("Follow up", "⏰"),
}


def calendar_events(jobs):
    """Every dated event, oldest first. Follow-ups only for active applications."""

    events = []

    for job in jobs:
        for field, (kind, icon) in EVENT_KINDS.items():
            day = job.get(field)

            if not day:
                continue
            if field == "follow_up_on" and job.get("stage") not in {"Applied", "Interview"}:
                continue
            if field == "deadline" and job.get("stage") != "Saved":
                continue

            events.append({
                "date": day, "kind": kind, "icon": icon, "field": field,
                "job_id": job.get("id"), "company": job.get("company", ""), "title": job.get("title", ""),
            })

    return sorted(events, key=lambda e: (e["date"], e["kind"]))


def group_events(events, today=None):
    """Agenda groups: Overdue, Today, Next 7 days, Later."""

    today = today or date.today()
    week = (today + timedelta(days=7)).isoformat()
    today_text = today.isoformat()

    groups = {"Overdue": [], "Today": [], "Next 7 days": [], "Later": []}

    for event in events:
        if event["date"] < today_text:
            # Past interviews are history, not overdue tasks.
            if event["field"] != "interview_on":
                groups["Overdue"].append(event)
        elif event["date"] == today_text:
            groups["Today"].append(event)
        elif event["date"] <= week:
            groups["Next 7 days"].append(event)
        else:
            groups["Later"].append(event)

    return groups


def _ics_escape(text):
    return (
        str(text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    )


def to_ics(events, now=None):
    """
    iCalendar file (RFC 5545) of all-day events, for Google Calendar,
    Outlook or Apple Calendar.
    """

    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")

    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ResumeAI//Job Tracker//EN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:ResumeAI job search",
    ]

    for event in events:
        start = date.fromisoformat(event["date"])
        end = start + timedelta(days=1)

        lines += [
            "BEGIN:VEVENT",
            f"UID:{event['job_id']}-{event['field']}-{event['date']}@resumeai",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start:%Y%m%d}",
            f"DTEND;VALUE=DATE:{end:%Y%m%d}",
            f"SUMMARY:{_ics_escape(event['kind'] + ': ' + event['company'] + ' – ' + event['title'])}",
            f"DESCRIPTION:{_ics_escape('Added from the ResumeAI job tracker.')}",
            "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT15H",
            f"DESCRIPTION:{_ics_escape(event['kind'] + ' tomorrow: ' + event['company'])}",
            "END:VALARM",
            "END:VEVENT",
        ]

    lines.append("END:VCALENDAR")

    return "\r\n".join(lines) + "\r\n"
