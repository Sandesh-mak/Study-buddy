"""Study Buddy — Streamlit Entry Point & Role-Scoped Router (FR-10, FR-11)."""

from __future__ import annotations

import streamlit as st

from auth.authorization import require_auth
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from ui.pages import login_register
from utils.config import load_settings
from utils.exceptions import AuthenticationError, ConfigurationError

STUDENT_PAGES: tuple[str, ...] = (
    "Overview & Analytics",
    "Courses & Tasks",
    "Dependencies",
    "Availability & Schedule",
)

ADMIN_PAGES: tuple[str, ...] = (
    "Admin Dashboard",
)


def _render_sidebar(username: str, role: str, email: str, pages: tuple[str, ...]) -> str:
    """Render sleek dark-navy role-scoped navigation menu and Logout control."""
    with st.sidebar:
        uh.render_sidebar_brand(username, role, email=email)
        st.divider()
        st.markdown('<div class="sb-nav-label">Workspace</div>', unsafe_allow_html=True)
        selected = st.radio("Navigation", pages, label_visibility="collapsed")
        st.divider()
        if st.button("Sign Out", use_container_width=True):
            sm.clear_session(st.session_state)
            sm.set_flash(st.session_state, "info", "You have been signed out.")
            st.rerun()
    return selected


def _route_student_page(selected: str) -> None:
    if selected == "Overview & Analytics":
        from ui.pages import student_overview

        student_overview.render()
    elif selected == "Courses & Tasks":
        from ui.pages import courses_tasks

        courses_tasks.render()
    elif selected == "Dependencies":
        from ui.pages import dependencies

        dependencies.render()
    elif selected == "Availability & Schedule":
        from ui.pages import availability_schedule

        availability_schedule.render()


def _route_admin_page(selected: str) -> None:
    if selected == "Admin Dashboard":
        from ui.pages import admin_dashboard

        admin_dashboard.render()


def main() -> None:
    settings = load_settings()
    st.set_page_config(
        page_title=settings.app_name,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    uh.inject_custom_styles()
    sm.init_session_state(st.session_state)
    uh.render_flash_messages(st.session_state)

    if not sm.is_authenticated(st.session_state):
        login_register.render()
        return

    token = sm.get_token(st.session_state)
    try:
        with sm.open_app_db() as conn:
            auth_ctx = require_auth(conn, token)
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return
    except ConfigurationError as exc:
        uh.show_error(exc)
        return

    # Keep session metadata synchronized with authoritative DB state
    st.session_state["user_id"] = auth_ctx.user_id
    st.session_state["username"] = auth_ctx.username
    st.session_state["user_email"] = auth_ctx.email
    st.session_state["user_role"] = auth_ctx.role
    st.session_state["preferred_session_hours"] = auth_ctx.preferred_session_hours

    if auth_ctx.role == "admin":
        selected = _render_sidebar(auth_ctx.username, "Admin", auth_ctx.email, ADMIN_PAGES)
        _route_admin_page(selected)
    else:
        selected = _render_sidebar(auth_ctx.username, "Student", auth_ctx.email, STUDENT_PAGES)
        _route_student_page(selected)


if __name__ == "__main__":
    main()
