"""Privacy-preserving SaaS Administrator Dashboard (FR-10, NFR-08)."""

from __future__ import annotations

import streamlit as st

from services import admin_service
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from utils.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

DEFAULT_ACCOUNT_CARD_LIMIT = 20


def _load_admin_data(token: str | None) -> tuple[dict[str, int], list[dict]] | None:
    try:
        with sm.open_app_db() as conn:
            summary = admin_service.get_system_summary(conn, token)
            accounts = admin_service.list_accounts(conn, token)
        return summary, accounts
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return None
    except (AuthorizationError, Exception) as exc:
        uh.show_error(exc)
        return None


def _account_status_label(is_active: int | bool) -> str:
    return "Active" if int(is_active) == 1 else "Inactive"


def _role_accent(role: str) -> str:
    return "amber" if str(role).strip().lower() == "admin" else "indigo"


def _render_account_distribution(summary: dict[str, int]) -> None:
    """Render visual system-level ratios built strictly from aggregate counts."""
    total = max(int(summary["total_users"]), 0)
    active = int(summary["active_users"])
    inactive = int(summary["inactive_users"])
    students = int(summary["student_count"])
    admins = int(summary["admin_count"])

    active_pct = (active / total * 100.0) if total > 0 else 0.0
    student_pct = (students / total * 100.0) if total > 0 else 0.0
    admin_pct = (admins / total * 100.0) if total > 0 else 0.0

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        uh.render_meter_bars(
            [
                {
                    "label": "Active Account Ratio",
                    "right_text": f"{active}/{total} active ({inactive} inactive)",
                    "pct": active_pct,
                    "accent": "emerald" if inactive == 0 else "amber",
                    "badge_text": f"{active_pct:.0f}%",
                }
            ]
        )
    with col_b:
        uh.render_meter_bars(
            [
                {
                    "label": "Role Mix (Students vs Admins)",
                    "right_text": f"{students} student · {admins} admin",
                    "pct": student_pct,
                    "accent": "indigo",
                    "badge_text": f"{admin_pct:.0f}% admin",
                }
            ]
        )


def _render_account_cards(accounts: list[dict], current_admin_id: int | None) -> None:
    """Render privacy-safe account metadata cards with no coursework details."""
    parts: list[str] = []
    for a in accounts:
        aid = int(a["id"])
        username = str(a["username"])
        email = str(a["email"])
        role = str(a["role"]).lower()
        status_label = _account_status_label(a["is_active"])
        is_active = status_label == "Active"
        is_self = current_admin_id is not None and int(current_admin_id) == aid
        initial = uh._esc((username[:1] or "U").upper())

        border_fg = uh.ACCENT_HEX["emerald" if is_active else "rose"][0]
        avatar_bg = (
            "linear-gradient(135deg,#F59E0B,#D97706)"
            if role == "admin"
            else "linear-gradient(135deg,#6366F1,#38BDF8)"
        )
        self_chip = (
            '<span class="sb-pill" style="color:#4338CA;background:#EEF2FF;">You</span>'
            if is_self
            else ""
        )

        parts.extend(
            [
                f'<div class="sb-card" style="border-left:4px solid {border_fg};padding:0.82rem 1rem;">',
                '<div class="sb-card-row" style="align-items:center;">',
                '<div style="display:flex;align-items:center;gap:0.75rem;min-width:220px;flex:1;">',
                f'<div style="width:38px;height:38px;border-radius:999px;background:{avatar_bg};'
                f'color:#FFFFFF;font-weight:700;font-size:0.9rem;display:flex;align-items:center;'
                f'justify-content:center;flex-shrink:0;">{initial}</div>',
                '<div style="min-width:0;flex:1;">',
                '<div style="display:flex;align-items:center;gap:0.42rem;flex-wrap:wrap;margin-bottom:0.16rem;">',
                f'<span class="sb-card-title" style="font-size:0.94rem;">{uh._esc(username)}</span>',
                f'<span class="sb-chip">#{aid}</span>',
                uh.pill_html(role.title(), _role_accent(role)),
                uh.pill_html(status_label, uh.status_accent(status_label)),
                self_chip,
                '</div>',
                f'<div class="sb-card-meta" style="display:flex;gap:0.5rem;flex-wrap:wrap;align-items:center;">',
                f'<span>{uh._esc(email)}</span>',
                '<span>·</span>',
                f'<span>Session {float(a["preferred_session_hours"]):.1f}h</span>',
                '<span>·</span>',
                f'<span>Created {uh._esc(str(a["created_at"])[:10])}</span>',
                '</div></div></div>',
                '<div style="text-align:right;min-width:120px;">',
                '<div style="font-size:0.68rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.05em;">Updated (UTC)</div>',
                f'<div style="font-size:0.78rem;color:#334155;font-variant-numeric:tabular-nums;margin-top:0.12rem;">'
                f'{uh._esc(str(a["updated_at"])[:19].replace("T", " "))}</div>',
                '</div></div></div>',
            ]
        )
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def render() -> None:
    """Render aggregate system metrics and privacy-safe account management."""
    token = sm.get_token(st.session_state)
    loaded = _load_admin_data(token)
    if loaded is None:
        return
    summary, accounts = loaded

    total_users = int(summary["total_users"])
    active_users = int(summary["active_users"])
    inactive_users = int(summary["inactive_users"])
    active_pct = (active_users / total_users * 100.0) if total_users > 0 else 0.0

    uh.render_page_header(
        "Admin Dashboard",
        "System-level account statistics and access controls only. Private student courses, tasks, and schedules are isolated and never shown here.",
        eyebrow="System Oversight",
        badge="Metadata Only · NFR-08",
    )

    # 1. Aggregate System Metrics (no private coursework)
    uh.render_kpi_row(
        [
            ("Total Users", total_users, "Registered", "indigo"),
            ("Active Accounts", active_users, f"{active_pct:.0f}% active", "emerald"),
            (
                "Inactive Accounts",
                inactive_users,
                "Disabled" if inactive_users > 0 else "None",
                "rose" if inactive_users > 0 else "slate",
            ),
            ("Students", int(summary["student_count"]), "Student role", "indigo"),
            ("Admins", int(summary["admin_count"]), "Admin role", "amber"),
        ]
    )

    _render_account_distribution(summary)

    uh.render_alert_card(
        "Privacy Boundary Active (NFR-08)",
        "Administrators manage account status and roles using account metadata only. "
        "Student courses, tasks, dependencies, availability, and schedules are strictly isolated at the service and database layers.",
        severity="info",
    )

    st.divider()

    # 2. Account Directory (Metadata Only)
    uh.render_section_header(
        f"Registered Accounts ({len(accounts)})",
        "Search and filter accounts by role or activation status without accessing academic data.",
    )
    if not accounts:
        uh.render_empty_card(
            "No accounts found",
            "Registered user accounts will appear here as metadata entries.",
            icon="◇",
        )
        return

    f1, f2, f3, f4 = st.columns([1.45, 0.95, 0.95, 1.05])
    with f1:
        search_q = st.text_input(
            "Search Accounts",
            placeholder="Search username or email...",
            key="admin_search_q",
        )
    with f2:
        role_filter = st.selectbox(
            "Role Filter",
            ["All Roles", "student", "admin"],
            format_func=lambda r: r if r == "All Roles" else r.title(),
            key="admin_role_filter",
        )
    with f3:
        status_filter = st.selectbox(
            "Status Filter",
            ["All Statuses", "Active", "Inactive"],
            key="admin_status_filter",
        )
    with f4:
        view_mode = st.radio(
            "Display Mode",
            ["Directory Cards", "Table View"],
            horizontal=True,
            key="admin_view_mode",
        )

    filtered = accounts
    if role_filter != "All Roles":
        filtered = [a for a in filtered if str(a["role"]).lower() == role_filter]
    if status_filter != "All Statuses":
        filtered = [
            a for a in filtered if _account_status_label(a["is_active"]) == status_filter
        ]
    if search_q.strip():
        needle = search_q.strip().lower()
        filtered = [
            a
            for a in filtered
            if needle in str(a["username"]).lower() or needle in str(a["email"]).lower()
        ]

    current_admin_raw = st.session_state.get("user_id")
    current_admin_id = int(current_admin_raw) if current_admin_raw is not None else None

    if not filtered:
        uh.render_empty_card(
            "No matching accounts",
            "Try clearing your search query or adjusting the role and status filters.",
            icon="⌕",
        )
    elif view_mode == "Directory Cards":
        show_all = False
        if len(filtered) > DEFAULT_ACCOUNT_CARD_LIMIT:
            show_all = st.checkbox(
                f"Show all {len(filtered)} matching accounts",
                value=False,
                key="admin_show_all_cards",
            )
        visible_accounts = filtered if show_all else filtered[:DEFAULT_ACCOUNT_CARD_LIMIT]
        _render_account_cards(visible_accounts, current_admin_id)
        if not show_all and len(filtered) > DEFAULT_ACCOUNT_CARD_LIMIT:
            st.caption(
                f"Showing {DEFAULT_ACCOUNT_CARD_LIMIT} of {len(filtered)} account(s). "
                "Toggle above or switch to Table View to inspect all records."
            )
    else:
        table_rows = [
            {
                "ID": a["id"],
                "Username": a["username"],
                "Email": a["email"],
                "Role": a["role"],
                "Status": _account_status_label(a["is_active"]),
                "Session (h)": a["preferred_session_hours"],
                "Created (UTC)": a["created_at"],
                "Updated (UTC)": a["updated_at"],
            }
            for a in filtered
        ]
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

    st.divider()

    # 3. Account Status & Role Oversight
    uh.render_section_header(
        "Manage Account Access",
        "Activate/deactivate accounts or reassign roles. Self-lockout safeguards prevent deactivating or demoting your own admin session.",
    )
    account_map = {
        f"[{a['id']}] {a['username']} — {a['role']} ({_account_status_label(a['is_active'])})": a
        for a in accounts
    }
    selected_label = st.selectbox(
        "Select Account",
        list(account_map.keys()),
        key="admin_account_sel",
    )
    target = account_map[selected_label]
    target_id = int(target["id"])
    target_is_active = int(target["is_active"]) == 1
    current_role = str(target["role"]).lower()
    is_self = current_admin_id is not None and current_admin_id == target_id

    # Selected account summary card
    sel_status = _account_status_label(target_is_active)
    sel_fg = uh.ACCENT_HEX["emerald" if target_is_active else "rose"][0]
    sel_parts = [
        f'<div class="sb-card" style="border-left:4px solid {sel_fg};padding:0.75rem 1rem;">',
        '<div class="sb-card-row" style="align-items:center;">',
        '<div>',
        f'<div class="sb-card-title">{uh._esc(target["username"])} <span class="sb-chip">#{target_id}</span></div>',
        f'<div class="sb-card-meta">{uh._esc(target["email"])} · Created {uh._esc(str(target["created_at"])[:10])}</div>',
        '</div>',
        '<div style="display:flex;gap:0.4rem;align-items:center;flex-wrap:wrap;">',
        uh.pill_html(current_role.title(), _role_accent(current_role)),
        uh.pill_html(sel_status, uh.status_accent(sel_status)),
        '<span class="sb-pill" style="color:#4338CA;background:#EEF2FF;">You</span>' if is_self else '',
        '</div></div></div>',
    ]
    st.markdown(uh._html_block(sel_parts), unsafe_allow_html=True)

    if is_self:
        uh.render_alert_card(
            "Self-Protection Lockout Guard",
            "You selected your own admin account. Self-deactivation and self-demotion are blocked to prevent losing admin access.",
            severity="medium",
        )

    col_status, col_role = st.columns(2, gap="medium")

    with col_status:
        st.markdown(
            uh._html_block(
                [
                    '<div class="sb-card" style="padding:0.82rem 0.96rem;margin-bottom:0.45rem;">',
                    '<div style="font-size:0.72rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.06em;">Account Status</div>',
                    f'<div style="font-size:0.9rem;color:#0F172A;margin-top:0.2rem;">Current: <strong>{uh._esc(sel_status)}</strong></div>',
                    '</div>',
                ]
            ),
            unsafe_allow_html=True,
        )
        if target_is_active:
            if st.button(
                "Deactivate Account",
                key=f"btn_deact_{target_id}",
                disabled=is_self,
                use_container_width=True,
            ):
                try:
                    with sm.open_app_db() as conn:
                        admin_service.set_account_active(conn, token, target_id, False)
                    sm.set_flash(
                        st.session_state,
                        "success",
                        f"Account '{target['username']}' deactivated.",
                    )
                    st.rerun()
                except AuthenticationError as exc:
                    sm.expire_and_redirect(str(exc))
                    return
                except (ConflictError, NotFoundError, AuthorizationError) as exc:
                    uh.show_error(exc)
                except Exception as exc:
                    uh.show_error(exc)
        else:
            if st.button(
                "Activate Account",
                key=f"btn_act_{target_id}",
                type="primary",
                use_container_width=True,
            ):
                try:
                    with sm.open_app_db() as conn:
                        admin_service.set_account_active(conn, token, target_id, True)
                    sm.set_flash(
                        st.session_state,
                        "success",
                        f"Account '{target['username']}' activated.",
                    )
                    st.rerun()
                except AuthenticationError as exc:
                    sm.expire_and_redirect(str(exc))
                    return
                except (ConflictError, NotFoundError, AuthorizationError) as exc:
                    uh.show_error(exc)
                except Exception as exc:
                    uh.show_error(exc)

    with col_role:
        st.markdown(
            uh._html_block(
                [
                    '<div class="sb-card" style="padding:0.82rem 0.96rem;margin-bottom:0.45rem;">',
                    '<div style="font-size:0.72rem;font-weight:700;color:#64748B;text-transform:uppercase;letter-spacing:0.06em;">Account Role</div>',
                    f'<div style="font-size:0.9rem;color:#0F172A;margin-top:0.2rem;">Current: <strong>{uh._esc(current_role.title())}</strong></div>',
                    '</div>',
                ]
            ),
            unsafe_allow_html=True,
        )
        role_options = ["student", "admin"]
        role_idx = role_options.index(current_role) if current_role in role_options else 0
        chosen_role = st.selectbox(
            "New Role",
            role_options,
            index=role_idx,
            format_func=lambda r: r.title(),
            disabled=is_self,
            key=f"role_sel_{target_id}",
        )
        if st.button(
            "Update Role",
            key=f"btn_role_{target_id}",
            type="primary",
            disabled=is_self or chosen_role == current_role,
            use_container_width=True,
        ):
            try:
                with sm.open_app_db() as conn:
                    admin_service.set_account_role(conn, token, target_id, chosen_role)
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Updated '{target['username']}' role to '{chosen_role}'.",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ConflictError, ValidationError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)
