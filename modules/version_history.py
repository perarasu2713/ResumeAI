"""
Version History page (no AI).

Keep several tailored versions of the resume and cover letter,
as Teal and Kickresume do: save, restore, compare two versions
line by line, and back them up as a JSON file.
"""

from datetime import date
from html import escape

import streamlit as st

from components import ui
from services.export_utils import safe_filename
from services.template_registry import theme_name_for
from services.version_history import (
    MAX_VERSIONS,
    add_version,
    diff_lines,
    diff_summary,
    new_version,
    versions_from_json,
    versions_to_json,
    word_count,
)


def _versions():
    return st.session_state.setdefault("doc_versions", [])


def _restore(version):
    """Make a saved version the current resume, cover letter and design."""

    if version.get("resume"):
        st.session_state["generated_resume"] = version["resume"]
        st.session_state["resume_generated"] = True
        st.session_state["resume_editor_source"] = None

    if version.get("cover_letter"):
        st.session_state["generated_cover_letter"] = version["cover_letter"]
        st.session_state["cover_letter_generated"] = True
        st.session_state["cover_editor_source"] = None

    if version.get("template"):
        st.session_state["selected_template"] = version["template"]

    st.session_state["template_color"] = version.get("accent")

    # Let template and colour pickers on other pages show the restored choice.
    for key in ("builder_template", "template_color_pills", "builder_color_pills", "cover_color_pills", "export_color_pills"):
        st.session_state.pop(key, None)
    st.session_state["versions_flash"] = f"Restored “{version['name']}”. Resume Builder, Templates and Export now use it."


def _delete(version_id):
    st.session_state["doc_versions"] = [v for v in _versions() if v["id"] != version_id]
    st.session_state["versions_flash"] = "Version deleted."


def _save_form():

    resume = st.session_state.get("generated_resume", "")
    letter = st.session_state.get("generated_cover_letter", "")
    profile = st.session_state.get("user_profile") or {}

    with st.container(border=True):
        st.markdown("**Save the current documents as a version**")

        if not resume and not letter:
            st.caption("Generate a resume or cover letter first; then save it here before you try another variation.")
            return

        default_name = " – ".join(x for x in (profile.get("target_company"), profile.get("target_role")) if x) or ""

        col1, col2 = st.columns([1.4, 1])
        with col1:
            name = st.text_input("Version name", value=default_name, max_chars=80, key="version_name",
                                 placeholder="e.g. Zoho – Python Intern")
        with col2:
            note = st.text_input("Note (optional)", max_chars=200, key="version_note", placeholder="e.g. Shorter summary")

        parts = []
        if resume:
            parts.append(f"resume ({word_count(resume)} words)")
        if letter:
            parts.append(f"cover letter ({word_count(letter)} words)")
        st.caption("Will save: " + " and ".join(parts) + f", template {st.session_state.get('selected_template', 'default')}.")

        if st.button("Save version", type="primary", icon="💾", key="version_save"):
            version = new_version(
                name, resume, letter, st.session_state.get("selected_template", ""),
                st.session_state.get("template_color"), note,
            )
            st.session_state["doc_versions"] = add_version(_versions(), version)
            st.session_state["versions_flash"] = f"Saved “{version['name']}”."
            st.rerun()


def _list(versions):

    current = st.session_state.get("generated_resume", "")

    for version in versions:
        with st.container(border=True):
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                badges = ""
                if version["resume"] and version["resume"] == current:
                    badges += ui.pill("Current", "success") + " "
                if version.get("template"):
                    colour = theme_name_for(version.get("accent")) or "Default colour"
                    badges += ui.pill(f"{version['template']} · {colour}", "neutral")

                st.html(
                    f'<div style="font-weight:700; color:#101828;">{escape(version["name"])}</div>'
                    f'<div style="color:#667085; font-size:12.5px; margin:2px 0 6px;">Saved {escape(version["saved_at"])} · '
                    f'Resume {word_count(version["resume"])} words · Cover letter {word_count(version["cover_letter"])} words</div>'
                    + badges
                    + (f'<div style="color:#475467; font-size:13px; margin-top:6px;">{escape(version["note"])}</div>' if version.get("note") else "")
                )

            with col2:
                st.button("Restore", key=f"restore_{version['id']}", icon="↩️", use_container_width=True,
                          on_click=_restore, args=(version,))
            with col3:
                st.button("Delete", key=f"delete_{version['id']}", icon="🗑️", use_container_width=True,
                          on_click=_delete, args=(version["id"],))


def _compare(versions):

    options = {"Current documents": {
        "resume": st.session_state.get("generated_resume", ""),
        "cover_letter": st.session_state.get("generated_cover_letter", ""),
    }}
    for version in versions:
        options[f"{version['name']} ({version['saved_at']})"] = version

    names = list(options)

    col1, col2, col3 = st.columns([1, 1, 0.8])
    with col1:
        old = st.selectbox("Older", names, index=min(1, len(names) - 1), key="compare_old")
    with col2:
        new = st.selectbox("Newer", names, index=0, key="compare_new")
    with col3:
        part = st.segmented_control("Document", ["Resume", "Cover letter"], default="Resume", key="compare_part") or "Resume"

    field = "resume" if part == "Resume" else "cover_letter"
    diff = diff_lines(options[old].get(field, ""), options[new].get(field, ""))
    summary = diff_summary(diff)

    if not summary["added"] and not summary["removed"]:
        st.info("These two versions are identical.")
        return

    st.html(
        ui.pill(f"+{summary['added']} lines added", "success") + " "
        + ui.pill(f"−{summary['removed']} lines removed", "warning")
    )

    styles = {
        "added": "background:#dff6f2; color:#05603a;",
        "removed": "background:#fff1d6; color:#9a5b00; text-decoration:line-through;",
        "same": "color:#475467;",
    }
    signs = {"added": "+", "removed": "−", "same": " "}

    rows = "".join(
        f'<div style="{styles[status]} padding:2px 10px; border-radius:4px; white-space:pre-wrap;">'
        f'<b style="display:inline-block; width:14px;">{signs[status]}</b>{escape(line) or "&nbsp;"}</div>'
        for status, line in diff
    )

    st.html(f'<div class="rai-card" style="font-family:Consolas, monospace; font-size:12.5px; line-height:1.6; max-height:520px; overflow:auto;">{rows}</div>')


def _backup(versions):

    col1, col2 = st.columns(2, gap="large")

    with col1:
        st.markdown("**Back up**")
        st.caption("Versions are saved to your account. Download a backup file if you want an offline copy.")
        st.download_button("Download versions (JSON)", data=versions_to_json(versions),
                           file_name=safe_filename("ResumeAI_Versions", date.today().isoformat(), extension="json"),
                           mime="application/json", icon="⬇️", disabled=not versions, key="versions_download")

    with col2:
        st.markdown("**Restore a backup**")
        uploaded = st.file_uploader("Versions file", type=["json"], key="versions_upload", label_visibility="collapsed")

        if uploaded is not None and st.button("Load versions", icon="📥", key="versions_load"):
            try:
                loaded = versions_from_json(uploaded.getvalue().decode("utf-8-sig"))
            except (ValueError, UnicodeDecodeError) as error:
                st.error(str(error) if isinstance(error, ValueError) else "The file must be UTF-8 JSON.")
            else:
                known = {v["id"] for v in versions}
                merged = versions + [v for v in loaded if v["id"] not in known]
                st.session_state["doc_versions"] = merged[:MAX_VERSIONS]
                st.session_state["versions_flash"] = f"Loaded {len(loaded)} versions."
                st.rerun()


def render_version_history():

    ui.page_header(
        "🕘",
        "Version History",
        "Keep a tailored resume and cover letter for every application. "
        "Save versions, restore any of them and see exactly what changed.",
        eyebrow="Instant Tools",
    )

    flash = st.session_state.pop("versions_flash", None)
    if flash:
        st.success(flash)

    _save_form()

    versions = _versions()

    if not versions:
        st.write("")
        ui.empty_state("🕘", "No saved versions yet", "Save your first version above, then experiment freely: you can always go back.")
        _backup(versions)
        return

    st.write("")
    tab_list, tab_compare, tab_backup = st.tabs([f"Saved versions ({len(versions)})", "Compare", "Backup"])

    with tab_list:
        _list(versions)
        st.caption(f"Up to {MAX_VERSIONS} versions are kept; the oldest is removed after that.")
    with tab_compare:
        _compare(versions)
    with tab_backup:
        _backup(versions)
