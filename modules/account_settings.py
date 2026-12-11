"""
Account Settings page: profile details, password and account deletion.

A full page with fixed cards replaces the old pop-up menu, so forms do
not jump around, messages are always visible, and nothing is hidden
inside a scrolling pop-up.
"""

import html

import streamlit as st

from components import ui
from services import auth_service
from services.auth_service import AuthError
from services.storage_service import StorageError
from config.settings import get_storage_settings


CHANGE_KEYS = ("cp_current", "cp_new", "cp_confirm")


def _card_head(icon, title, text, tone=""):
    st.html(
        f"""
        <div class="rai-acc-head {tone}">
            <div class="rai-acc-icon">{icon}</div>
            <div><h3>{html.escape(title)}</h3><p>{html.escape(text)}</p></div>
        </div>
        """
    )


def _profile_card(user):

    method = "Google" if user.provider == "google" else "Email and password"
    storage = "Secure cloud database" if get_storage_settings().uses_supabase else "This computer (local file)"

    with st.container(key="acc_card_profile"):
        _card_head("👤", "Your account", "The details you use to sign in to ResumeAI.")

        rows = [
            ("Name", user.name or "Not set"),
            ("Email", user.email),
            ("Sign-in method", method),
            ("Work saved in", storage),
        ]

        st.html(
            '<div class="rai-acc-rows">'
            + "".join(
                f'<div class="rai-acc-row"><span>{html.escape(label)}</span><b>{html.escape(value)}</b></div>'
                for label, value in rows
            )
            + "</div>"
        )

        st.html(
            '<div class="rai-acc-note">💾 Your profile, documents, analyses and job tracker save automatically '
            "after every change.</div>"
        )


def _password_card(user):

    with st.container(key="acc_card_password"):

        if user.provider != "password":
            _card_head("🔑", "Password", "You sign in with Google, so there is no ResumeAI password to change.")
            st.html(
                '<div class="rai-acc-note">To change your password, update it in your Google account. '
                "You will keep signing in here with the same Google button.</div>"
            )
            return

        _card_head("🔑", "Change password", "Use at least 8 characters with a letter and a number.")

        # Clear the fields after a successful change (must happen before the widgets are drawn).
        if st.session_state.pop("_cp_reset", False):
            for key in CHANGE_KEYS:
                st.session_state[key] = ""

        with st.form("change_password_form", border=False, clear_on_submit=False):
            current = st.text_input("Current password", type="password", key="cp_current",
                                    autocomplete="current-password")

            col1, col2 = st.columns(2)
            with col1:
                new = st.text_input("New password", type="password", key="cp_new", autocomplete="new-password")
            with col2:
                confirm = st.text_input("Confirm new password", type="password", key="cp_confirm",
                                        autocomplete="new-password")

            submitted = st.form_submit_button("Update password", type="primary", width="content")

        result = st.session_state.pop("_cp_result", None)

        if submitted:
            try:
                auth_service.change_password(user, current, new, confirm)
            except (AuthError, StorageError) as error:
                st.error(str(error), icon=":material/error:")
            else:
                st.session_state["_cp_reset"] = True
                st.session_state["_cp_result"] = "ok"
                st.rerun()

        elif result == "ok":
            st.success(
                "Password updated. Use your new password the next time you log in. If your browser offers to "
                "update the saved password, choose Update.",
                icon=":material/check_circle:",
            )


def _danger_card(on_delete):

    with st.container(key="acc_card_danger"):
        _card_head("⚠️", "Delete account", "Permanently delete your account and everything saved in it.", "danger")

        st.html(
            '<div class="rai-acc-note">This removes your profile, resumes, cover letters, analyses, job tracker '
            "and saved versions. It cannot be undone. Download anything you want to keep first.</div>"
        )

        sure = st.checkbox("I understand that this cannot be undone", key="account_delete_confirm")
        st.button("Delete my account", type="primary", disabled=not sure, on_click=on_delete,
                  key="account_delete", icon=":material/delete_forever:")


def render_account_settings(user, on_logout, on_delete):

    ui.page_header("⚙️", "Account Settings", "Manage how you sign in and what is saved to your account.",
                   eyebrow="Your account")

    left, right = st.columns([1, 1], gap="medium")

    with left:
        _profile_card(user)
        with st.container(key="acc_card_session"):
            _card_head("🚪", "Sign out", "Your work is already saved. Log back in any time to continue.")
            st.button("Log out", key="account_logout_page", icon=":material/logout:", on_click=on_logout)

    with right:
        _password_card(user)
        _danger_card(on_delete)
