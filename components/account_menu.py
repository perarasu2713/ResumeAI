"""Account card in the sidebar: who is logged in, with fixed Settings and Log out buttons."""

import html

import streamlit as st


ACCOUNT_PAGE = "Account Settings"


def open_account_settings():
    # A hidden navigation option, so every sidebar link still works normally afterwards.
    st.session_state["nav_page"] = ACCOUNT_PAGE


def render_account_menu(user, on_logout, on_delete=None):

    name = html.escape(user.name or user.email)
    email = html.escape(user.email)
    method = "Google" if user.provider == "google" else "Email"

    st.html(
        f"""
        <div class="rai-account">
            <div class="rai-account-avatar">{html.escape(user.initials)}</div>
            <div class="rai-account-text"><b>{name}</b><span>{email}</span></div>
            <div class="rai-account-badge">{method}</div>
        </div>
        """
    )

    if st.session_state.get("_workspace_save_failed"):
        st.html(
            '<div class="rai-notice" style="font-size:12px;margin:6px 0;">⚠️ <span>Your latest changes are not '
            'saved yet. They will be saved automatically when the connection is back.</span></div>'
        )

    with st.container(key="account_actions", horizontal=True, gap="small"):
        st.button("Settings", key="account_settings_btn", icon=":material/settings:", width="stretch",
                  on_click=open_account_settings,
                  type="primary" if st.session_state.get("nav_page") == ACCOUNT_PAGE else "secondary")
        st.button("Log out", key="account_logout", icon=":material/logout:", width="stretch",
                  on_click=on_logout)
