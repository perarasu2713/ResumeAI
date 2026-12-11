"""
Job Tracker.

Inspired by the Teal and Jobscan job trackers: a pipeline board
(Saved → Applied → Interview → Offer / Rejected), follow-up
reminders, response rate, CSV export/import, and one click to
target the resume, cover letter and ATS review at a saved job.
"""

from datetime import date, timedelta
from html import escape

import streamlit as st

from components import ui
from services.export_utils import safe_filename
from services.job_tracker import (
    FOLLOW_UP_DAYS,
    STAGES,
    calendar_events,
    group_events,
    to_ics,
    due_follow_ups,
    from_csv,
    move_to_stage,
    new_job,
    normalize_job,
    pipeline_counts,
    response_rate,
    to_csv,
)
from services.profile_service import new_profile


STAGE_ICONS = {"Saved": "🔖", "Applied": "📨", "Interview": "🗣️", "Offer": "🎉", "Rejected": "📁"}
STAGE_TONES = {"Saved": "neutral", "Applied": "primary", "Interview": "warning", "Offer": "success", "Rejected": "neutral"}

# Widgets on other pages that show the target job; cleared so they pick up the new one.
TARGET_WIDGET_KEYS = [
    "pf__target_role", "pf__target_company", "pf__job_description",
    "cl_company", "cl_title", "cl_jd", "ats_job_description", "interview_jd",
]


def _as_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _jobs():
    return st.session_state.setdefault("tracked_jobs", [])


def _save(jobs, flash=None):
    st.session_state["tracked_jobs"] = jobs
    if flash:
        st.session_state["tracker_flash"] = flash


def _replace(job):
    _save([job if j["id"] == job["id"] else j for j in _jobs()])


def _move(job_id, stage):
    for job in _jobs():
        if job["id"] == job_id:
            _replace(move_to_stage(job, stage))
            st.session_state["tracker_flash"] = f"Moved {job['company']} to {stage}."


def _delete(job_id):
    _save([j for j in _jobs() if j["id"] != job_id], "Job removed.")


def _snooze(job_id):
    for job in _jobs():
        if job["id"] == job_id:
            _replace(dict(job, follow_up_on=(date.today() + timedelta(days=FOLLOW_UP_DAYS)).isoformat()))
            st.session_state["tracker_flash"] = f"Follow-up for {job['company']} moved to next week."


def _write_follow_up(job):
    """Open Career Messages with a follow-up email ready to generate."""

    st.session_state["messages_prefill"] = {
        "email_type": "Application follow-up",
        "company": job["company"],
        "role": job["title"],
    }
    st.session_state["nav_page"] = "Career Messages"


def target_job(job):
    """Make this job the target for the profile and every AI tool."""

    profile = dict(st.session_state.get("user_profile") or new_profile())
    profile["target_role"] = job.get("title", "")
    profile["target_company"] = job.get("company", "")

    if job.get("job_description", "").strip():
        profile["job_description"] = job["job_description"]

    st.session_state["user_profile"] = profile

    for key in TARGET_WIDGET_KEYS:
        st.session_state.pop(key, None)

    st.session_state["tracker_flash"] = (
        f"Now targeting {job.get('title')} at {job.get('company')}. "
        "Resume Builder, Cover Letter, ATS Review and Interview Coach will use this job."
    )


def _metrics(jobs):

    counts = pipeline_counts(jobs)
    rate = response_rate(jobs)

    columns = st.columns(5)
    values = [
        ("Tracked jobs", len(jobs), "In your pipeline", None),
        ("Applied", sum(counts[s] for s in ["Applied", "Interview", "Offer", "Rejected"]), "Applications sent", None),
        ("Interviews", counts["Interview"], "In progress", None),
        ("Offers", counts["Offer"], "Congratulations!" if counts["Offer"] else "Keep going", None),
        ("Response rate", f"{rate}%" if rate is not None else "—", "Interview or offer", rate),
    ]

    for column, (label, value, hint, percent) in zip(columns, values):
        with column:
            ui.stat_card(label, value, hint, percent)


def _follow_up_alerts(jobs):

    due = due_follow_ups(jobs)

    if not due:
        return

    with st.container(border=True):
        st.markdown(f"**⏰ Follow-ups due ({len(due)})**")
        st.caption("A short, polite follow-up about a week after applying keeps you on the recruiter's radar.")

        for job in due:
            col1, col2, col3 = st.columns([3, 1.2, 1.2])
            with col1:
                st.markdown(f"**{job['company']}** — {job['title']}  ·  due {job['follow_up_on']}")
            with col2:
                st.button("Write email", key=f"fu_mail_{job['id']}", icon="✉️", use_container_width=True,
                          on_click=_write_follow_up, args=(job,))
            with col3:
                st.button("Snooze 1 week", key=f"fu_snooze_{job['id']}", on_click=_snooze, args=(job["id"],), use_container_width=True)


def _add_form():

    with st.expander("➕  Add a job", expanded=not _jobs()):
        with st.form("tracker_add", clear_on_submit=True):

            col1, col2, col3 = st.columns(3)
            with col1:
                company = st.text_input("Company *", placeholder="e.g. Zoho")
            with col2:
                title = st.text_input("Job title *", placeholder="e.g. Python Developer Intern")
            with col3:
                stage = st.selectbox("Stage", STAGES)

            col1, col2, col3 = st.columns(3)
            with col1:
                link = st.text_input("Job link", placeholder="https://...")
            with col2:
                location = st.text_input("Location", placeholder="e.g. Chennai / Remote")
            with col3:
                salary = st.text_input("Salary / stipend", placeholder="e.g. 15,000 per month")

            col1, col2, col3 = st.columns(3)
            with col1:
                applied_on = st.date_input("Date applied", value=None, format="DD/MM/YYYY")
            with col2:
                follow_up_on = st.date_input("Follow up on", value=None, format="DD/MM/YYYY", help=f"Left empty, it is set {FOLLOW_UP_DAYS} days after applying.")
            with col3:
                excitement = st.slider("Excitement", 1, 5, 3)

            col1, col2 = st.columns(2)
            with col1:
                interview_on = st.date_input("Interview date", value=None, format="DD/MM/YYYY")
            with col2:
                deadline = st.date_input("Application deadline", value=None, format="DD/MM/YYYY",
                                         help="Shown in the calendar while the job is in Saved.")

            job_description = st.text_area("Job description (optional)", height=110, max_chars=15000,
                                           help="Saved with the job so you can target your resume at it later.")
            notes = st.text_area("Notes", height=70, max_chars=2000, placeholder="Contact person, referral, interview rounds...")

            if st.form_submit_button("Save job", type="primary", icon="💾"):
                if not company.strip() or not title.strip():
                    st.error("Company and job title are required.")
                    return

                job = new_job(
                    company=company, title=title, link=link.strip(), location=location.strip(),
                    salary=salary.strip(), applied_on=applied_on or "", follow_up_on=follow_up_on or "",
                    excitement=excitement, notes=notes.strip(), job_description=job_description.strip(),
                    interview_on=interview_on or "", deadline=deadline or "",
                )

                if stage != "Saved":
                    job = move_to_stage(job, stage)

                _save([*_jobs(), job], f"Saved {job['title']} at {job['company']}.")
                st.rerun()


def _card(job):

    stars = "★" * job["excitement"] + "☆" * (5 - job["excitement"])
    dates = []
    if job.get("applied_on"):
        dates.append(f"Applied {job['applied_on']}")
    if job.get("follow_up_on") and job["stage"] in {"Applied", "Interview"}:
        overdue = job["follow_up_on"] <= date.today().isoformat()
        dates.append(("⏰ " if overdue else "") + f"Follow up {job['follow_up_on']}")

    if job.get("interview_on") and job["interview_on"] >= date.today().isoformat():
        dates.append(f"🗣️ Interview {job['interview_on']}")

    with st.container(border=True):
        st.html(
            f'<div style="font-weight:700; color:#101828; font-size:14px;">{escape(job["company"])}</div>'
            f'<div style="color:#475467; font-size:13px; margin-bottom:4px;">{escape(job["title"])}</div>'
            f'<div style="color:#f59e0b; font-size:13px; letter-spacing:1px;">{stars}</div>'
            + "".join(f'<div style="color:#667085; font-size:11.5px;">{escape(d)}</div>' for d in dates)
        )

        with st.popover("Manage", icon=":material/more_horiz:", use_container_width=True):
            st.markdown(f"**{job['title']}** at **{job['company']}**")

            if job.get("location") or job.get("salary"):
                st.caption(" · ".join(v for v in [job.get("location"), job.get("salary")] if v))
            if job.get("link"):
                st.markdown(f"[Open job posting]({job['link']})")

            new_stage = st.selectbox("Stage", STAGES, index=STAGES.index(job["stage"]), key=f"stage_{job['id']}")
            if new_stage != job["stage"]:
                _move(job["id"], new_stage)
                st.rerun()

            notes = st.text_area("Notes", value=job.get("notes", ""), key=f"notes_{job['id']}", height=80, max_chars=2000)
            jd = st.text_area("Job description", value=job.get("job_description", ""), key=f"jd_{job['id']}", height=80, max_chars=15000)

            col1, col2 = st.columns(2)
            with col1:
                interview_on = st.date_input("Interview date", value=_as_date(job.get("interview_on")),
                                             format="DD/MM/YYYY", key=f"iv_{job['id']}")
            with col2:
                deadline = st.date_input("Deadline", value=_as_date(job.get("deadline")),
                                         format="DD/MM/YYYY", key=f"dl_{job['id']}")

            if st.button("Save changes", key=f"save_{job['id']}", use_container_width=True):
                _replace(normalize_job(dict(
                    job, notes=notes.strip(), job_description=jd.strip(),
                    interview_on=interview_on or "", deadline=deadline or "",
                )))
                st.session_state["tracker_flash"] = "Saved."
                st.rerun()

            st.button("🎯 Target this job", key=f"target_{job['id']}", type="primary", use_container_width=True,
                      on_click=target_job, args=(job,),
                      help="Use this role, company and job description in every AI tool.")

            st.button("Delete", key=f"del_{job['id']}", icon="🗑️", use_container_width=True, on_click=_delete, args=(job["id"],))


def _board(jobs):

    columns = st.columns(len(STAGES), gap="small")

    for column, stage in zip(columns, STAGES):
        stage_jobs = sorted((j for j in jobs if j["stage"] == stage), key=lambda j: -j["excitement"])

        with column:
            st.html(
                f'<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">'
                f'<b style="font-size:13.5px; color:#344054;">{STAGE_ICONS[stage]} {stage}</b>'
                f'{ui.pill(str(len(stage_jobs)), STAGE_TONES[stage])}</div>'
            )

            if not stage_jobs:
                st.caption("No jobs")

            for job in stage_jobs:
                _card(job)


GROUP_TONES = {"Overdue": "warning", "Today": "primary", "Next 7 days": "success", "Later": "neutral"}


def _calendar(jobs):
    """Agenda of interviews, deadlines and follow-ups, with calendar export."""

    events = calendar_events(jobs)
    upcoming = [e for e in events if e["date"] >= date.today().isoformat()]

    col1, col2 = st.columns([2, 1])
    with col1:
        st.caption("Interviews, application deadlines and follow-ups from your tracked jobs.")
    with col2:
        st.download_button(
            "Add to my calendar (.ics)",
            data=to_ics(upcoming),
            file_name=safe_filename("ResumeAI_Job_Calendar", extension="ics"),
            mime="text/calendar",
            icon="📅",
            use_container_width=True,
            disabled=not upcoming,
            key="tracker_ics",
            help="Opens in Google Calendar, Outlook or Apple Calendar, with a reminder the evening before.",
        )

    if not events:
        ui.empty_state("📅", "No dates yet", "Add an interview date or deadline to a job (Manage → dates), or move a job to Applied.")
        return

    for group, items in group_events(events).items():
        if not items:
            continue

        st.html(f'<div style="margin:14px 0 6px;">{ui.pill(f"{group} · {len(items)}", GROUP_TONES[group])}</div>')

        for event in items:
            day = date.fromisoformat(event["date"])
            st.html(
                '<div class="rai-card" style="padding:10px 16px; margin-bottom:6px; display:flex; gap:16px; align-items:center;">'
                f'<div style="min-width:64px; text-align:center;"><div style="font-size:11px; color:#667085; text-transform:uppercase;">{day:%a}</div>'
                f'<div style="font-size:20px; font-weight:800; color:#101828; line-height:1.1;">{day:%d}</div>'
                f'<div style="font-size:11px; color:#667085;">{day:%b %Y}</div></div>'
                f'<div><div style="font-weight:600; color:#101828;">{event["icon"]} {escape(event["kind"])}</div>'
                f'<div style="color:#475467; font-size:13px;">{escape(event["company"])} — {escape(event["title"])}</div></div></div>'
            )

    st.caption("Import the .ics file once per update: in Google Calendar use Settings → Import & export → Import.")


def _table(jobs):

    rows = [
        {
            "Company": j["company"], "Title": j["title"], "Stage": j["stage"],
            "Applied": j["applied_on"], "Follow up": j["follow_up_on"], "Interview": j.get("interview_on", ""),
            "Excitement": "★" * j["excitement"], "Location": j["location"],
            "Salary": j["salary"], "Link": j["link"] or None,
        }
        for j in jobs
    ]

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True,
        column_config={"Link": st.column_config.LinkColumn("Link", display_text="Open")},
    )


def _import_export(jobs):

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**Export**")
        st.caption("Open in Excel or Google Sheets, or keep it to re-import next time.")
        st.download_button(
            "Download tracker (CSV)",
            data=to_csv(jobs),
            file_name=safe_filename("Job_Tracker", date.today().isoformat(), extension="csv"),
            mime="text/csv",
            icon="⬇️",
            disabled=not jobs,
        )

    with col2:
        st.markdown("**Import**")
        uploaded = st.file_uploader("Import a tracker CSV", type=["csv"], key="tracker_upload", label_visibility="collapsed")

        if uploaded is not None and st.button("Add jobs from file", icon="📥"):
            try:
                imported = from_csv(uploaded.getvalue().decode("utf-8-sig"))
            except (ValueError, UnicodeDecodeError) as error:
                st.error(str(error) if isinstance(error, ValueError) else "The file must be a UTF-8 CSV.")
            else:
                _save([*jobs, *imported], f"Imported {len(imported)} jobs.")
                st.rerun()


def render_job_tracker():

    ui.page_header(
        "📋",
        "Job Tracker",
        "Track every application from saved to offer, get follow-up reminders, "
        "and point your resume and cover letter at any job in one click.",
        eyebrow="Career Tools",
    )

    flash = st.session_state.pop("tracker_flash", None)
    if flash:
        st.success(flash)

    jobs = _jobs()

    _metrics(jobs)
    st.write("")
    _follow_up_alerts(jobs)
    _add_form()

    if not jobs:
        st.write("")
        ui.empty_state("📋", "No jobs tracked yet", "Add the jobs you want or have applied for to build your pipeline.")
        _import_export(jobs)
        return

    tab_board, tab_calendar, tab_table, tab_files = st.tabs(["Board", "Calendar", "Table", "Import / Export"])

    with tab_calendar:
        _calendar(jobs)

    with tab_board:
        _board(jobs)
    with tab_table:
        _table(jobs)
    with tab_files:
        _import_export(jobs)

    ui.notice("🔒", "Your tracker is saved to your account and only you can see it. Download the CSV if you want a spreadsheet copy.")
