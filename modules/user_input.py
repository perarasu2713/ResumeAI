"""
Career Profile editor.

Split-screen layout used by leading resume builders:
- Left: the profile organised into section tabs, with repeatable
  entries for education, experience, projects and more.
- Right: profile strength with the highest-value improvements,
  and a live resume-style preview that updates as you type.

Every change autosaves to st.session_state["user_profile"], the
single source of truth used by all AI tools.
"""

import streamlit as st

from components import ui
from components.profile_preview import render_profile_preview
from services.ai_errors import friendly_error_message, log_error
from services.profile_import_service import import_profile_from_resume
from services.writer_service import improve_highlights
from services.profile_service import (
    EXPERIENCE_LEVELS,
    EXPERIENCE_TYPES,
    PROFICIENCY_LEVELS,
    calculate_profile_strength,
    new_entry,
    new_profile,
    normalize_profile,
    profile_from_json,
    profile_readiness,
    profile_to_json,
    sample_profile,
    split_items,
    validate_email,
    validate_phone,
    validate_url,
)


WIDGET_PREFIX = "pf__"
JD_MAX_CHARS = 15000


# ---------------------------------------------------------------
# State helpers
# ---------------------------------------------------------------

def _profile():
    """Return the live profile, creating or upgrading it if needed."""

    profile = st.session_state.get("user_profile")

    if not isinstance(profile, dict) or not isinstance(profile.get("education"), list):
        profile = normalize_profile(profile) if isinstance(profile, dict) else new_profile()
        st.session_state["user_profile"] = profile

    return profile


def _clear_widget_state():
    for key in [k for k in st.session_state.keys() if str(k).startswith(WIDGET_PREFIX)]:
        del st.session_state[key]


def _replace_profile(profile):
    """Swap in a new profile and reset all editor widgets to match it."""

    st.session_state["user_profile"] = profile
    _clear_widget_state()


def _key(*parts):
    return WIDGET_PREFIX + "__".join(str(part) for part in parts)


def _seed(key, value):
    """
    Give a widget its starting value from the profile.

    The profile, not the widget, is the permanent store, so values
    survive switching pages (Streamlit forgets widgets that are not
    on screen).
    """

    if key not in st.session_state:
        st.session_state[key] = value


# ---------------------------------------------------------------
# Field widgets bound to the profile
# ---------------------------------------------------------------

def _text(target, field, label, key_parts, placeholder="", area=False, height=None, help_text=None, max_chars=None):

    key = _key(*key_parts)
    _seed(key, str(target.get(field) or ""))

    if area:
        value = st.text_area(label, key=key, placeholder=placeholder, height=height, help=help_text, max_chars=max_chars)
    else:
        value = st.text_input(label, key=key, placeholder=placeholder, help=help_text)

    target[field] = value.strip() if field not in {"highlights", "job_description", "summary"} else value
    return target[field]


def _select(target, field, label, options, key_parts):

    key = _key(*key_parts)
    current = target.get(field)
    _seed(key, current if current in options else options[0])

    target[field] = st.selectbox(label, options, key=key)
    return target[field]


def _checkbox(target, field, label, key_parts):

    key = _key(*key_parts)
    _seed(key, bool(target.get(field)))

    target[field] = st.checkbox(label, key=key)
    return target[field]


def _error(message):
    st.caption(f":red[{message}]")


# ---------------------------------------------------------------
# AI writer (accept / discard suggestions)
# ---------------------------------------------------------------

def _find_entry(section, entry_id):
    return next((e for e in _profile()[section] if e.get("id") == entry_id), None)


def _accept_suggestion(section, entry_id):
    """Runs before the page is drawn, so the text box can be updated."""

    bullets = st.session_state.pop(f"pf_suggest_{entry_id}", None)
    entry = _find_entry(section, entry_id)

    if bullets and entry is not None:
        text = "\n".join(bullets)
        entry["highlights"] = text
        st.session_state[_key(section, entry_id, "highlights")] = text


def _discard_suggestion(entry_id):
    st.session_state.pop(f"pf_suggest_{entry_id}", None)


def _ai_writer(section, entry):
    """'Improve with AI' for one entry, grounded in the user's own words."""

    entry_id = entry["id"]
    suggestion = st.session_state.get(f"pf_suggest_{entry_id}")

    if suggestion:
        bullets = "".join(f"<li>{ui.clean(b)}</li>" for b in suggestion)
        st.html(
            f"""
            <div class="rai-card" style="border-color:#c7c9ff; background:#fbfbff;">
                <div class="rai-tips-title" style="color:#4f46e5;">✨ AI suggestion: review before accepting</div>
                <ul style="margin:6px 0 0 18px; padding:0; font-size:13.5px; color:#1f2937;">{bullets}</ul>
                <div style="font-size:12px; color:#5d6b82; margin-top:8px;">Rewritten from your own points only. No new facts or numbers were added.</div>
            </div>
            """
        )
        col1, col2 = st.columns(2)
        with col1:
            st.button("Accept", key=_key(section, entry_id, "accept"), type="primary", icon="✅",
                      use_container_width=True, on_click=_accept_suggestion, args=(section, entry_id))
        with col2:
            st.button("Discard", key=_key(section, entry_id, "discard"), icon="✖️",
                      use_container_width=True, on_click=_discard_suggestion, args=(entry_id,))
        return

    if st.button("Improve with AI", key=_key(section, entry_id, "improve"), icon="✨",
                 help="Rewrites your points with stronger action verbs. Keeps your facts; adds nothing new."):

        profile = _profile()

        try:
            with st.spinner("Improving your points..."):
                st.session_state[f"pf_suggest_{entry_id}"] = improve_highlights(
                    entry, section, profile.get("target_role", ""), profile.get("job_description", ""),
                )
            st.rerun()
        except Exception as error:
            log_error("AI writer failed", error)
            st.error(friendly_error_message(error))


# ---------------------------------------------------------------
# Repeatable entries
# ---------------------------------------------------------------

def _add_entry(section):
    profile = _profile()
    entry = new_entry(section)
    profile[section].append(entry)
    st.session_state["pf_open_entry"] = entry["id"]


def _remove_entry(section, entry_id):
    profile = _profile()
    profile[section] = [e for e in profile[section] if e.get("id") != entry_id]

    for key in [k for k in st.session_state.keys() if str(k).startswith(_key(section, entry_id))]:
        del st.session_state[key]


def _entries(section, title_fn, render_fields, add_label, empty_text):

    profile = _profile()
    entries = profile[section]

    if not entries:
        st.caption(empty_text)

    for index, entry in enumerate(entries):

        title = title_fn(entry) or f"New entry {index + 1}"
        is_open = (
            st.session_state.get("pf_open_entry") == entry["id"]
            or not any(str(v).strip() for k, v in entry.items() if k not in {"id", "type", "proficiency", "current"})
        )

        with st.expander(title, expanded=is_open):
            render_fields(entry)

            st.button(
                "Remove",
                key=_key(section, entry["id"], "remove"),
                type="tertiary",
                icon="🗑️",
                on_click=_remove_entry,
                args=(section, entry["id"]),
            )

    st.button(
        add_label,
        key=_key(section, "add"),
        icon="➕",
        on_click=_add_entry,
        args=(section,),
    )


# ---------------------------------------------------------------
# Section tabs
# ---------------------------------------------------------------

def _contact_tab(profile):

    ui.notice("💡", "Recruiters scan contact details first. Use a professional email, and add a LinkedIn or GitHub link so they can learn more about you.")
    st.write("")

    col1, col2 = st.columns(2)

    with col1:
        _text(profile, "full_name", "Full name *", ("full_name",), "e.g. Aarav Sharma")

        email = _text(profile, "email", "Email address *", ("email",), "name@example.com")
        if email and not validate_email(email):
            _error("Enter a valid email address.")

        _text(profile, "location", "Location", ("location",), "City, Country")

    with col2:
        _text(profile, "headline", "Professional headline", ("headline",), "e.g. Aspiring Python Developer",
              help_text="A short title shown under your name.")

        phone = _text(profile, "phone", "Phone number", ("phone",), "+91 98765 43210")
        if phone and not validate_phone(phone):
            _error("Use 7 to 15 digits, for example +91 98765 43210.")

    col1, col2, col3 = st.columns(3)

    for column, field, label, placeholder in (
        (col1, "linkedin", "LinkedIn", "linkedin.com/in/username"),
        (col2, "github", "GitHub", "github.com/username"),
        (col3, "portfolio", "Portfolio", "yourname.dev"),
    ):
        with column:
            value = _text(profile, field, label, (field,), placeholder)
            if value and not validate_url(value):
                _error("Enter a valid web address.")


def _target_tab(profile):

    ui.notice("🎯", "Adding the job you want lets the AI emphasise your most relevant skills. Paste the full job description for the best results.")
    st.write("")

    col1, col2, col3 = st.columns(3)

    with col1:
        _text(profile, "target_role", "Target job role *", ("target_role",), "e.g. Junior Python Developer")

    with col2:
        _text(profile, "target_company", "Target company", ("target_company",), "e.g. Infosys")

    with col3:
        _select(profile, "experience_level", "Experience level", EXPERIENCE_LEVELS, ("experience_level",))

    _text(profile, "job_description", "Job description", ("job_description",),
          "Paste the complete job description here...", area=True, height=180, max_chars=JD_MAX_CHARS)

    _text(profile, "summary", "Your own summary (optional)", ("summary",),
          "Leave empty and the AI will write one from your real details.", area=True, height=100,
          help_text="If you write one, the AI polishes it instead of writing a new one.")


def _education_tab(profile):

    ui.notice("🎓", "List your most recent education first. Include your CGPA if it is 7.0 or higher, or as your college recommends.")
    st.write("")

    def title(entry):
        degree = " ".join(part for part in (entry.get("degree"), entry.get("field")) if part)
        return " · ".join(part for part in (degree, entry.get("institution")) if part)

    def fields(entry):
        k = ("education", entry["id"])
        col1, col2 = st.columns(2)
        with col1:
            _text(entry, "degree", "Degree *", k + ("degree",), "e.g. B.Tech")
            _text(entry, "institution", "Institution *", k + ("institution",), "College or university")
            _text(entry, "start", "Start year", k + ("start",), "e.g. 2024")
        with col2:
            _text(entry, "field", "Field of study", k + ("field",), "e.g. Information Technology")
            _text(entry, "location", "Location", k + ("location",), "City")
            _text(entry, "end", "Graduation year (or expected)", k + ("end",), "e.g. 2028")
        _text(entry, "grade", "CGPA / Percentage", k + ("grade",), "e.g. 8.4 CGPA")
        _text(entry, "coursework", "Relevant coursework", k + ("coursework",), "e.g. Data Structures, DBMS, Web Technologies")

    _entries("education", title, fields, "Add education", "No education added yet.")


def _experience_tab(profile):

    ui.notice("💼", "Internships, part-time jobs, freelance and volunteer work all count. Write one achievement per line and start each line with an action verb such as Built, Designed or Improved.")
    st.write("")

    def title(entry):
        return " · ".join(part for part in (entry.get("title"), entry.get("company")) if part)

    def fields(entry):
        k = ("experience", entry["id"])
        col1, col2 = st.columns(2)
        with col1:
            _text(entry, "title", "Job title *", k + ("title",), "e.g. Software Developer Intern")
            _select(entry, "type", "Type", EXPERIENCE_TYPES, k + ("type",))
            _text(entry, "start", "Start date", k + ("start",), "e.g. Jun 2026")
        with col2:
            _text(entry, "company", "Company *", k + ("company",), "Company name")
            _text(entry, "location", "Location", k + ("location",), "City or Remote")
            current = _checkbox(entry, "current", "I currently work here", k + ("current",))
            if not current:
                _text(entry, "end", "End date", k + ("end",), "e.g. Aug 2026")
        _text(entry, "highlights", "What you did and achieved (one per line)", k + ("highlights",),
              "Built REST APIs for the internal reporting tool\nReduced report generation time by automating SQL queries",
              area=True, height=120)
        _ai_writer("experience", entry)

    _entries("experience", title, fields, "Add experience", "No experience yet. That's fine for students: projects can show your skills.")


def _projects_tab(profile):

    ui.notice("🚀", "Projects are the strongest section for students. For each one, describe what you built, the technologies you used and the result.")
    st.write("")

    def title(entry):
        return entry.get("name", "")

    def fields(entry):
        k = ("projects", entry["id"])
        col1, col2 = st.columns(2)
        with col1:
            _text(entry, "name", "Project name *", k + ("name",), "e.g. Smart Expense Tracker")
            _text(entry, "technologies", "Technologies used", k + ("technologies",), "e.g. Python, Streamlit, SQLite")
        with col2:
            _text(entry, "role", "Your role", k + ("role",), "e.g. Developer, Team lead")
            link = _text(entry, "link", "Project link", k + ("link",), "github.com/you/project")
            if link and not validate_url(link):
                _error("Enter a valid web address.")
        _text(entry, "highlights", "Description (one point per line)", k + ("highlights",),
              "Built a web app to track daily expenses\nAdded monthly charts by category",
              area=True, height=110)
        _ai_writer("projects", entry)

    _entries("projects", title, fields, "Add project", "No projects added yet.")


def _skills_tab(profile):

    ui.notice("🧠", "List skills you can discuss in an interview. Separate them with commas. ATS software matches these words against the job description.")
    st.write("")

    technical = _text(profile, "technical_skills", "Technical skills *", ("technical_skills",),
                      "Python, Java, SQL, HTML, CSS, React", area=True, height=90)
    count = len(split_items(technical))
    st.caption(f"{count} technical skill{'s' if count != 1 else ''} listed. Aim for 8 or more relevant skills.")

    col1, col2 = st.columns(2)
    with col1:
        _text(profile, "tools", "Tools and platforms", ("tools",), "Git, VS Code, MySQL, Postman", area=True, height=80)
    with col2:
        _text(profile, "soft_skills", "Soft skills", ("soft_skills",), "Communication, Teamwork, Problem Solving", area=True, height=80)


def _more_tab(profile):

    st.markdown("##### Certifications")
    _entries(
        "certifications",
        lambda e: " · ".join(p for p in (e.get("name"), e.get("issuer")) if p),
        lambda e: _cert_fields(e),
        "Add certification",
        "No certifications yet.",
    )

    st.markdown("##### Achievements and awards")
    _entries(
        "achievements",
        lambda e: e.get("title", ""),
        lambda e: _achievement_fields(e),
        "Add achievement",
        "No achievements yet. Hackathons, rankings, scholarships and competitions all count.",
    )

    st.markdown("##### Languages")
    _entries(
        "languages",
        lambda e: f"{e.get('language')} · {e.get('proficiency')}" if e.get("language") else "",
        lambda e: _language_fields(e),
        "Add language",
        "No languages yet.",
    )

    _text(profile, "interests", "Interests (optional)", ("interests",), "e.g. Open source, Chess, Photography")


def _cert_fields(entry):
    k = ("certifications", entry["id"])
    col1, col2 = st.columns(2)
    with col1:
        _text(entry, "name", "Certification name", k + ("name",), "e.g. Python for Everybody")
        _text(entry, "date", "Date", k + ("date",), "e.g. 2025")
    with col2:
        _text(entry, "issuer", "Issued by", k + ("issuer",), "e.g. Coursera")
        link = _text(entry, "link", "Credential link", k + ("link",), "Optional")
        if link and not validate_url(link):
            _error("Enter a valid web address.")


def _achievement_fields(entry):
    k = ("achievements", entry["id"])
    col1, col2 = st.columns([2, 1])
    with col1:
        _text(entry, "title", "Achievement", k + ("title",), "e.g. Finalist, Smart India Hackathon")
    with col2:
        _text(entry, "date", "Year", k + ("date",), "e.g. 2025")
    _text(entry, "details", "Details", k + ("details",), "e.g. Top 10 of 250 teams")


def _language_fields(entry):
    k = ("languages", entry["id"])
    col1, col2 = st.columns(2)
    with col1:
        _text(entry, "language", "Language", k + ("language",), "e.g. English")
    with col2:
        _select(entry, "proficiency", "Proficiency", PROFICIENCY_LEVELS, k + ("proficiency",))


# ---------------------------------------------------------------
# Toolbar: import, sample, save and load
# ---------------------------------------------------------------

PANEL_KEY = "pf_panel"


def _toggle_panel(name):
    st.session_state[PANEL_KEY] = None if st.session_state.get(PANEL_KEY) == name else name


def _close_panel():
    st.session_state[PANEL_KEY] = None


def _import_panel():
    """
    Upload panel shown inline under the toolbar. It is not a pop-up, so it
    stays open while a phone shows its file picker and after the upload.
    """

    with st.container(key="pf_import_panel", border=True):
        st.markdown("**📥 Import from your resume**")
        st.caption("Upload your existing PDF or Word resume. The AI copies your details into the form. "
                   "Nothing is invented. This replaces the current profile.")
        uploaded = st.file_uploader(
            "Resume file (PDF or Word, up to 10 MB)",
            key="pf_import_file",
            help="Choose your resume from Files, Downloads or Drive. The file type is checked after upload, "
                 "so it also works when a phone hides the file name.",
        )

        go, close = st.columns([2, 1])
        with go:
            clicked = st.button("Import details", type="primary", key="pf_import_go", use_container_width=True,
                                disabled=uploaded is None)
        with close:
            st.button("Close", key="pf_import_close", use_container_width=True, on_click=_close_panel)

        if clicked:
            try:
                with st.spinner("Reading your resume..."):
                    imported = import_profile_from_resume(uploaded)
                _replace_profile(imported)
                st.session_state[PANEL_KEY] = None
                st.session_state["pf_flash"] = "Your resume was imported. Please review every section."
                st.rerun()
            except Exception as error:
                log_error("Profile import failed", error)
                st.error(friendly_error_message(error))


def _open_panel(profile):

    with st.container(key="pf_open_panel", border=True):
        st.markdown("**📂 Open a saved profile file**")
        st.caption("Load a profile file you downloaded earlier. This replaces the current profile.")
        saved = st.file_uploader("Profile file (.json)", type=["json"], key="pf_json_file")

        go, close = st.columns([2, 1])
        with go:
            clicked = st.button("Load profile", type="primary", key="pf_json_go", use_container_width=True,
                                disabled=saved is None)
        with close:
            st.button("Close", key="pf_json_close", use_container_width=True, on_click=_close_panel)

        if clicked:
            try:
                _replace_profile(profile_from_json(saved.getvalue().decode("utf-8")))
                st.session_state[PANEL_KEY] = None
                st.session_state["pf_flash"] = "Profile loaded."
                st.rerun()
            except (ValueError, UnicodeDecodeError) as error:
                st.error(str(error) if isinstance(error, ValueError) else "This file could not be read.")


def _toolbar(profile):

    col1, col2, col3, col4 = st.columns(4)
    panel = st.session_state.get(PANEL_KEY)

    with col1:
        st.button("Import from resume", icon="📥", key="pf_import_toggle", use_container_width=True,
                  type="primary" if panel == "import" else "secondary",
                  on_click=_toggle_panel, args=("import",))

    with col2:
        st.button("Open saved profile", icon="📂", key="pf_open_toggle", use_container_width=True,
                  type="primary" if panel == "open" else "secondary",
                  on_click=_toggle_panel, args=("open",))

    with col3:
        st.download_button(
            "Save profile file",
            data=profile_to_json(profile),
            file_name="ResumeAI_Profile.json",
            mime="application/json",
            icon="💾",
            use_container_width=True,
            help="Your profile is already saved to your account. This file is an extra offline copy.",
        )

    with col4:
        with st.popover("More", icon=":material/more_horiz:", use_container_width=True):
            if st.button("Load sample profile", key="pf_sample", use_container_width=True,
                         help="Fills the form with a fictional student profile for demonstration."):
                _replace_profile(sample_profile())
                st.session_state["pf_flash"] = "Sample profile loaded. It is fictional, so replace it with your own details."
                st.rerun()
            if st.button("Clear profile", key="pf_clear", use_container_width=True):
                _replace_profile(new_profile())
                st.rerun()

    if panel == "import":
        _import_panel()
    elif panel == "open":
        _open_panel(profile)


# ---------------------------------------------------------------
# Page
# ---------------------------------------------------------------

def _go_to_resume():
    st.session_state.nav_page = "Resume Builder"


def render_personal_information():

    profile = _profile()

    ui.page_header(
        "👤",
        "Career Profile",
        "Enter your details once. Every AI tool uses this profile, and "
        "nothing is invented beyond what you provide. Changes save automatically.",
        eyebrow="Step 1 of 4",
    )

    flash = st.session_state.pop("pf_flash", None)
    if flash:
        st.success(flash)

    _toolbar(profile)
    st.write("")

    left, right = st.columns([1.5, 1], gap="large")

    with left, st.container(key="profile_form"):
        tabs = st.tabs(["Contact", "Target job", "Education", "Experience", "Projects", "Skills", "More"])

        with tabs[0]:
            _contact_tab(profile)
        with tabs[1]:
            _target_tab(profile)
        with tabs[2]:
            _education_tab(profile)
        with tabs[3]:
            _experience_tab(profile)
        with tabs[4]:
            _projects_tab(profile)
        with tabs[5]:
            _skills_tab(profile)
        with tabs[6]:
            _more_tab(profile)

    # The profile now holds every value typed in this run.
    st.session_state["user_profile"] = profile

    ready, problems = profile_readiness(profile)

    with right:
        ui.sticky_marker()
        ui.score_panel(calculate_profile_strength(profile))

        st.write("")

        if ready:
            st.html(ui.pill("✓ Ready for AI tools", "success"))
            st.button(
                "Continue to Resume Builder",
                type="primary",
                icon="➡️",
                use_container_width=True,
                on_click=_go_to_resume,
            )
        else:
            st.html(ui.pill("Complete the required fields", "warning"))
            st.caption(" · ".join(problems[:4]))

        st.write("")
        st.markdown("**Live preview**")
        render_profile_preview(profile)
        st.caption("This preview shows your raw details. The AI Resume Builder rewrites them into polished, job-targeted content.")
