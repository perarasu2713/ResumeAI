"""
Phrase Library page (no AI).

Search a job title and add ready-to-adapt summaries, bullet points
and skills to the career profile with one click, as in Resume Now's
and Zety's content suggestions. Bracketed parts must be replaced
with the user's own real details.
"""

import re
from html import escape

import streamlit as st

from components import ui
from services.content_library import (
    ROLES,
    SKILL_FIELDS,
    add_items,
    add_line,
    best_role_for,
    categories,
    placeholders,
    search_roles,
)
from services.profile_service import filled_entries, new_profile


def highlight_placeholders(text):
    """Escaped HTML with [placeholders] marked in amber."""

    return re.sub(
        r"\[[^\]]+\]",
        lambda m: f'<mark style="background:#fff1d6; color:#9a5b00; border-radius:4px; padding:0 3px;">{m.group(0)}</mark>',
        escape(text or ""),
    )


def _profile():
    return dict(st.session_state.get("user_profile") or new_profile())


def _save(profile, widget_keys, flash, undo):
    """Store the profile, refresh the editor fields it changed, keep one undo step."""

    st.session_state["user_profile"] = profile

    for key in widget_keys:
        st.session_state.pop(key, None)

    st.session_state["phrase_undo"] = undo
    st.session_state["phrase_flash"] = flash


def _use_summary(text):
    profile = _profile()
    undo = ("summary", None, profile.get("summary", ""))
    profile["summary"] = text
    _save(profile, ["pf__summary"], "Summary added to your profile. Replace the [brackets] with your own details.", undo)


def _add_bullet(section, entry_id, text):

    profile = _profile()
    entries = [dict(e) for e in profile.get(section) or []]

    for entry in entries:
        if entry.get("id") == entry_id:
            previous = entry.get("highlights", "")
            entry["highlights"], added = add_line(previous, text)

            if not added:
                st.session_state["phrase_flash"] = "That bullet is already in this entry."
                return

            profile[section] = entries
            _save(profile, [f"pf__{section}__{entry_id}__highlights"],
                  "Bullet added. Open Career Profile to replace the [brackets] with real details.",
                  (section, entry_id, previous))
            return


def _add_skills(field, items):

    profile = _profile()
    previous = profile.get(field, "")
    profile[field], added = add_items(previous, items)

    if not added:
        st.session_state["phrase_flash"] = "Those skills are already in your profile."
        return

    _save(profile, [f"pf__{field}"], f"Added {len(added)} skill{'s' if len(added) != 1 else ''}: {', '.join(added)}.",
          (field, None, previous))


def _undo():

    undo = st.session_state.pop("phrase_undo", None)

    if not undo:
        return

    field, entry_id, previous = undo
    profile = _profile()

    if entry_id is None:
        profile[field] = previous
        st.session_state.pop(f"pf__{field}", None)
    else:
        entries = [dict(e) for e in profile.get(field) or []]
        for entry in entries:
            if entry.get("id") == entry_id:
                entry["highlights"] = previous
        profile[field] = entries
        st.session_state.pop(f"pf__{field}__{entry_id}__highlights", None)

    st.session_state["user_profile"] = profile
    st.session_state["phrase_flash"] = "Last change undone."


def _go_profile():
    st.session_state.nav_page = "Personal Information"


def _targets(profile):
    """Experience and project entries a bullet can be added to."""

    targets = {}

    for entry in filled_entries(profile, "experience"):
        label = " · ".join(x for x in (entry.get("title"), entry.get("company")) if x)
        targets[f"Experience · {label}"] = ("experience", entry["id"])

    for entry in filled_entries(profile, "projects"):
        targets[f"Project · {entry.get('name')}"] = ("projects", entry["id"])

    return targets


def _pick_role(profile):

    with st.container(border=True):
        col1, col2 = st.columns([1.6, 1])

        with col1:
            query = st.text_input("Search by job title", key="phrase_query", placeholder="e.g. Python developer, data analyst, HR, accountant")
        with col2:
            category = st.selectbox("Category", ["All categories", *categories()], key="phrase_category")

        roles = search_roles(query, None if category == "All categories" else category)

        if not roles:
            st.caption("No match. Try a broader title, such as “developer”, “analyst” or “marketing”.")
            roles = list(ROLES)

        preferred = st.session_state.get("phrase_role") or best_role_for(profile.get("target_role"))
        if st.session_state.get("phrase_role_pick") not in roles:
            st.session_state["phrase_role_pick"] = preferred if preferred in roles else roles[0]

        role = st.pills("Job title", roles, key="phrase_role_pick", selection_mode="single") or roles[0]

    return role


def _summaries(role):

    st.caption("Click **Use** to make it your profile summary. Your current summary can be restored with Undo.")

    for index, text in enumerate(ROLES[role]["summaries"]):
        with st.container(border=True):
            col1, col2 = st.columns([5, 1], vertical_alignment="center")
            with col1:
                st.html(f'<div style="font-size:14.5px; line-height:1.65; color:#1e293b;">{highlight_placeholders(text)}</div>')
            with col2:
                st.button("Use", key=f"phrase_sum_{role}_{index}", icon="➕", use_container_width=True,
                          on_click=_use_summary, args=(text,))


def _bullets(role, profile):

    targets = _targets(profile)

    if not targets:
        ui.empty_state("🧱", "Add an experience or project first",
                       "Bullet points are added to an internship, job or project in your profile.")
        st.button("Go to Career Profile", key="phrase_goto_profile", type="primary", icon="➡️", on_click=_go_profile)
        return

    target_label = st.selectbox("Add bullet points to", list(targets), key="phrase_target")
    section, entry_id = targets[target_label]

    current = next((e.get("highlights", "") for e in profile.get(section) or [] if e.get("id") == entry_id), "")
    existing = {line.strip() for line in current.splitlines()}

    for index, text in enumerate(ROLES[role]["bullets"]):
        added = text in existing
        col1, col2 = st.columns([5, 1], vertical_alignment="center")
        with col1:
            st.html(
                '<div class="rai-card" style="padding:12px 16px; font-size:14px; line-height:1.55;">'
                f'• {highlight_placeholders(text)}</div>'
            )
        with col2:
            st.button("Added" if added else "Add", key=f"phrase_bul_{role}_{index}", icon="✅" if added else "➕",
                      use_container_width=True, disabled=added,
                      on_click=_add_bullet, args=(section, entry_id, text))


def _skills(role, profile):

    st.caption("Select the skills you really have, then add them to your profile.")

    for field, label in SKILL_FIELDS.items():
        items = ROLES[role]["skills"].get(field, [])
        have = {i.strip().lower() for i in re.split(r"[,\n]", profile.get(field) or "") if i.strip()}
        new = [i for i in items if i.lower() not in have]

        with st.container(border=True):
            st.markdown(f"**{label}**")

            already = [i for i in items if i.lower() in have]
            if already:
                st.caption("Already in your profile: " + ", ".join(already))

            if not new:
                st.caption("Nothing new to add here.")
                continue

            chosen = st.pills(label, new, selection_mode="multi", key=f"phrase_sk_{role}_{field}", label_visibility="collapsed")
            st.button(f"Add {len(chosen or [])} selected" if chosen else "Add selected", key=f"phrase_sk_add_{role}_{field}",
                      icon="➕", disabled=not chosen, on_click=_add_skills, args=(field, list(chosen or [])))


def render_phrase_library():

    ui.page_header(
        "📚",
        "Phrase Library",
        "Ready-to-adapt summaries, bullet points and skills for 14 job titles. "
        "Add them to your profile in one click, then fill the [brackets] with your own facts.",
        eyebrow="Instant Tools",
    )

    flash = st.session_state.pop("phrase_flash", None)
    if flash:
        st.success(flash)

    profile = _profile()
    role = _pick_role(profile)

    col1, col2 = st.columns([4, 1], vertical_alignment="center")
    with col1:
        st.html(
            f'<div style="margin:8px 0 4px;">{ui.pill(ROLES[role]["category"], "primary")} '
            f'<b style="font-size:18px; color:#0f172a; margin-left:6px;">{escape(role)}</b></div>'
        )
    with col2:
        st.button("Undo last add", key="phrase_undo_btn", icon="↩️", use_container_width=True,
                  disabled="phrase_undo" not in st.session_state, on_click=_undo)

    tab_sum, tab_bul, tab_sk = st.tabs([
        f"Summaries ({len(ROLES[role]['summaries'])})",
        f"Bullet points ({len(ROLES[role]['bullets'])})",
        "Skills",
    ])

    with tab_sum:
        _summaries(role)
    with tab_bul:
        _bullets(role, profile)
    with tab_sk:
        _skills(role, profile)

    count = len(placeholders(profile.get("summary", "")) + [p for e in profile.get("experience", []) + profile.get("projects", []) for p in placeholders(e.get("highlights", ""))])
    if count:
        ui.notice("✏️", f"Your profile still has {count} [bracketed] part{'s' if count != 1 else ''} to fill in. "
                       "Replace each with your real detail, or delete the line if it is not true for you.")
    else:
        ui.notice("ℹ️", "Phrases are starting points, not facts. Only keep what is true for you, "
                       "and replace every [bracket] with your own detail.")
