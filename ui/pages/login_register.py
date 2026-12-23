"""Split-screen SaaS Authentication view: Login & Student Registration (FR-08, FR-09, FR-11)."""

from __future__ import annotations

import streamlit as st

from auth import auth_service
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from utils.exceptions import (
    AuthenticationError,
    ConfigurationError,
    ConflictError,
    ValidationError,
)


def _render_showcase_panel() -> None:
    """Render the dark indigo brand & capability showcase card."""
    parts = [
        '<div class="sb-auth-panel">',
        '<div class="sb-brand" style="padding:0 0 1.45rem 0;">',
        '<div class="sb-logo">SB</div>',
        '<div>',
        '<div class="sb-brand-name">Study Buddy</div>',
        '<div class="sb-brand-tag">Academic Workload Planner</div>',
        '</div></div>',
        '<div class="sb-auth-kicker">Multi-User · Local &amp; Private</div>',
        '<h1 class="sb-auth-h">Stay ahead of every deadline.</h1>',
        '<p class="sb-auth-p">',
        'Organize courses, rank assignments automatically, catch overloaded days early, ',
        'and build realistic study schedules around your real weekly capacity.',
        '</p>',
        '<div class="sb-auth-feat">',
        '<div class="sb-auth-dot">01</div>',
        '<div><div class="sb-auth-ft">Smart U / I / E Priority Engine</div>',
        '<div class="sb-auth-fd">Scores tasks using urgency, importance, and estimated effort.</div></div></div>',
        '<div class="sb-auth-feat">',
        '<div class="sb-auth-dot">02</div>',
        '<div><div class="sb-auth-ft">4-Way Conflict Detection</div>',
        '<div class="sb-auth-fd">Flags overloaded days, deadline clusters, prep shortfalls, and late prerequisites.</div></div></div>',
        '<div class="sb-auth-feat">',
        '<div class="sb-auth-dot">03</div>',
        '<div><div class="sb-auth-ft">Heuristic Study Scheduler</div>',
        '<div class="sb-auth-fd">Respects daily limits, preferred session blocks, and prerequisite chains.</div></div></div>',
        '<div class="sb-auth-feat" style="margin-bottom:1.5rem;">',
        '<div class="sb-auth-dot">04</div>',
        '<div><div class="sb-auth-ft">Isolated Per-User Security</div>',
        '<div class="sb-auth-fd">Salted bcrypt hashes, HS256 JWT sessions, and strict data ownership.</div></div></div>',
        '<div style="border-top:1px solid rgba(148,163,184,0.22);padding-top:0.9rem;'
        'display:flex;gap:0.5rem;flex-wrap:wrap;font-size:0.74rem;color:#94A3B8;">',
        '<span>JWT HS256</span><span>·</span><span>bcrypt</span><span>·</span>',
        '<span>SQLite FK Isolation</span><span>·</span><span>Role-Scoped Access</span>',
        '</div></div>',
    ]
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_demo_hint() -> None:
    """Render a subtle local-demo hint without exposing passwords."""
    parts = [
        '<div style="margin-top:0.9rem;background:#FFFFFF;border:1px solid #E2E8F0;'
        'border-radius:14px;padding:0.85rem 1.05rem;box-shadow:0 1px 2px rgba(15,23,42,0.04);">',
        '<div style="font-size:0.76rem;font-weight:700;color:#475569;text-transform:uppercase;'
        'letter-spacing:0.06em;margin-bottom:0.35rem;">Local Demo Accounts</div>',
        '<div style="display:flex;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.35rem;">',
        '<span class="sb-chip">sandesh_demo</span>',
        '<span class="sb-chip">aiman_demo</span>',
        '<span class="sb-chip">admin</span>',
        '</div>',
        '<div style="font-size:0.79rem;color:#64748B;line-height:1.4;">',
        'If demo seeding is enabled, look up the matching passwords in your local ',
        '<code style="background:#F1F5F9;padding:1px 5px;border-radius:4px;color:#334155;">.env</code> file.',
        '</div></div>',
    ]
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def render() -> None:
    """Render full-width split-screen Sign In and Student Registration views."""
    # Hide empty sidebar container strictly while unauthenticated
    st.markdown(
        "<style>"
        "section[data-testid='stSidebar'],button[data-testid='collapsedControl'],"
        "[data-testid='stSidebarCollapsedControl']{display:none !important;}"
        ".block-container{max-width:1080px !important;padding-top:2.2rem !important;}"
        "</style>",
        unsafe_allow_html=True,
    )

    col_brand, col_auth = st.columns([1.08, 1.0], gap="large")

    with col_brand:
        _render_showcase_panel()

    with col_auth:
        header_parts = [
            '<div style="margin:0.15rem 0 0.9rem 0;">',
            '<div class="sb-eyebrow">Account Access</div>',
            '<h2 style="font-size:1.58rem;font-weight:800;letter-spacing:-0.025em;'
            'color:#0F172A;margin:0;line-height:1.2;">Welcome to Study Buddy</h2>',
            '<p style="font-size:0.89rem;color:#64748B;margin:0.28rem 0 0 0;">',
            'Sign in to your workspace or create a new student account.',
            '</p></div>',
        ]
        st.markdown(uh._html_block(header_parts), unsafe_allow_html=True)

        tab_login, tab_register = st.tabs(["Sign In", "Create Student Account"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                identifier = st.text_input(
                    "Username or Email",
                    placeholder="e.g., sandesh_demo or student@university.edu",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                )
                st.write("")
                submitted = st.form_submit_button(
                    "Sign In",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                if not identifier.strip() or not password:
                    st.error("Please enter both your username/email and password.")
                else:
                    try:
                        with sm.open_app_db() as conn:
                            result = auth_service.login(
                                conn,
                                identifier=identifier.strip(),
                                password=password,
                            )
                        sm.set_auth_session(
                            st.session_state,
                            access_token=result["access_token"],
                            user=result["user"],
                        )
                        sm.set_flash(
                            st.session_state,
                            "success",
                            f"Welcome back, {result['user']['username']}!",
                        )
                        st.rerun()
                    except (AuthenticationError, ConfigurationError) as exc:
                        uh.show_error(exc)
                    except Exception as exc:
                        uh.show_error(exc)

            _render_demo_hint()

        with tab_register:
            with st.form("register_form", clear_on_submit=False):
                new_username = st.text_input(
                    "Username",
                    placeholder="3-30 chars (letters, numbers, '.', '_', '-')",
                )
                new_email = st.text_input(
                    "Email Address",
                    placeholder="student@university.edu",
                )
                c1, c2 = st.columns(2)
                with c1:
                    new_password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Min 8 characters",
                    )
                with c2:
                    confirm_password = st.text_input(
                        "Confirm Password",
                        type="password",
                        placeholder="Re-enter password",
                    )
                preferred_session = st.slider(
                    "Preferred Study Session Length (hours)",
                    min_value=0.5,
                    max_value=3.0,
                    value=1.5,
                    step=0.5,
                )
                reg_submitted = st.form_submit_button(
                    "Create Account",
                    type="primary",
                    use_container_width=True,
                )

            if reg_submitted:
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        with sm.open_app_db() as conn:
                            created = auth_service.register_student(
                                conn,
                                username=new_username,
                                email=new_email,
                                password=new_password,
                                preferred_session_hours=float(preferred_session),
                            )
                        st.success(
                            f"Account '{created['username']}' created! Switch to Sign In to log in."
                        )
                    except (ValidationError, ConflictError) as exc:
                        uh.show_error(exc)
                    except Exception as exc:
                        uh.show_error(exc)
