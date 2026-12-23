"""SaaS Task Dependencies & Prerequisite Graph page (FR-06, BR-01, BR-02)."""

from __future__ import annotations

import streamlit as st

from services import dependency_service, task_service
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from utils.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from utils.time_helpers import parse_iso_date


def _dependency_flag(dep: dict) -> str:
    """Classify a dependency link for visual status and conflict inspection."""
    task_done = dep["task_status"] == "Completed"
    prereq_done = dep["prerequisite_status"] == "Completed"
    if prereq_done or task_done:
        return "Resolved"
    if parse_iso_date(dep["prerequisite_deadline"]) > parse_iso_date(dep["task_deadline"]):
        return "Deadline Conflict"
    return "Blocking"


def _load_data(token: str | None) -> tuple[list[dict], list[dict]] | None:
    try:
        with sm.open_app_db() as conn:
            tasks = task_service.list_tasks(
                conn, token, refresh_scores=True, completed_last=True
            )
            deps = dependency_service.list_dependencies(conn, token)
        return tasks, deps
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return None
    except (AuthorizationError, Exception) as exc:
        uh.show_error(exc)
        return None


def _render_rule_strip() -> None:
    """Render concise chips summarizing active graph protection rules."""
    rules = (
        ("BR-02", "Self-links blocked"),
        ("DFS", "Circular chains blocked"),
        ("BR-01", "Incomplete prereq blocks Done"),
        ("BR-01", "Completed dependent blocks reopen"),
    )
    parts = [
        '<div style="display:flex;gap:0.45rem;flex-wrap:wrap;align-items:center;margin:0 0 0.85rem 0;">'
    ]
    for tag, text in rules:
        parts.append(
            '<span style="display:inline-flex;align-items:center;gap:0.36rem;'
            'background:#FFFFFF;border:1px solid #E2E8F0;border-radius:999px;'
            'padding:0.24rem 0.68rem;font-size:0.76rem;color:#475569;'
            'box-shadow:0 1px 2px rgba(15,23,42,0.03);">'
            f'<span class="sb-chip" style="padding:0 0.36rem;font-size:0.68rem;">{uh._esc(tag)}</span>'
            f'<span>{uh._esc(text)}</span>'
            '</span>'
        )
    parts.append('</div>')
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_flow_cards(deps: list[dict]) -> None:
    """Render visual prerequisite -> dependent pipeline cards."""
    parts: list[str] = []
    for d in deps:
        flag = _dependency_flag(d)
        flag_accent = uh.status_accent(flag)
        fg, bg = uh.ACCENT_HEX[flag_accent]
        arrow_label = "due after dependent" if flag == "Deadline Conflict" else "unlocks"

        prereq_pill = uh.pill_html(d["prerequisite_status"], uh.status_accent(d["prerequisite_status"]))
        task_pill = uh.pill_html(d["task_status"], uh.status_accent(d["task_status"]))
        flag_pill = uh.pill_html(flag, flag_accent)

        parts.extend(
            [
                f'<div class="sb-card" style="border-left:4px solid {fg};padding:0.86rem 1.02rem;">',
                '<div style="display:flex;align-items:center;justify-content:space-between;gap:0.75rem;flex-wrap:wrap;">',
                # Prerequisite node
                '<div style="flex:1.15;min-width:210px;background:#F8FAFC;border:1px solid #E2E8F0;'
                'border-radius:11px;padding:0.58rem 0.78rem;">',
                '<div style="display:flex;align-items:center;gap:0.35rem;flex-wrap:wrap;margin-bottom:0.22rem;">',
                '<span style="font-size:0.66rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#64748B;">Prerequisite</span>',
                f'<span class="sb-chip">#{uh._esc(d["prerequisite_task_id"])}</span>',
                f'<span class="sb-chip">{uh._esc(d["prerequisite_course_code"])}</span>',
                prereq_pill,
                '</div>',
                f'<div class="sb-card-title" style="font-size:0.9rem;">{uh._esc(d["prerequisite_title"])}</div>',
                f'<div class="sb-card-meta">Due {uh._esc(d["prerequisite_deadline"])}</div>',
                '</div>',
                # Connector arrow
                '<div style="text-align:center;min-width:92px;padding:0.15rem 0;">',
                f'<div style="font-size:1.15rem;font-weight:800;color:{fg};line-height:1;">&#8594;</div>',
                f'<div style="font-size:0.69rem;font-weight:700;color:{fg};background:{bg};'
                f'border-radius:999px;padding:0.12rem 0.5rem;display:inline-block;margin-top:0.2rem;">'
                f'{uh._esc(arrow_label)}</div>',
                '</div>',
                # Dependent node
                '<div style="flex:1.15;min-width:210px;background:#F8FAFC;border:1px solid #E2E8F0;'
                'border-radius:11px;padding:0.58rem 0.78rem;">',
                '<div style="display:flex;align-items:center;gap:0.35rem;flex-wrap:wrap;margin-bottom:0.22rem;">',
                '<span style="font-size:0.66rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#64748B;">Dependent</span>',
                f'<span class="sb-chip">#{uh._esc(d["task_id"])}</span>',
                f'<span class="sb-chip">{uh._esc(d["task_course_code"])}</span>',
                task_pill,
                '</div>',
                f'<div class="sb-card-title" style="font-size:0.9rem;">{uh._esc(d["task_title"])}</div>',
                f'<div class="sb-card-meta">Due {uh._esc(d["task_deadline"])}</div>',
                '</div>',
                # Status badge
                '<div style="min-width:118px;text-align:right;">',
                flag_pill,
                '</div>',
                '</div></div>',
            ]
        )
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def render() -> None:
    """Render SaaS prerequisite dependency manager with flow cards and conflict checks."""
    token = sm.get_token(st.session_state)
    loaded = _load_data(token)
    if loaded is None:
        return
    tasks, deps = loaded

    flagged = [(d, _dependency_flag(d)) for d in deps]
    deadline_conflicts = [d for d, f in flagged if f == "Deadline Conflict"]
    active_blocking = [d for d, f in flagged if f == "Blocking"]
    resolved_links = [d for d, f in flagged if f == "Resolved"]

    badge = (
        f"{len(deadline_conflicts)} Deadline Conflict(s)"
        if deadline_conflicts
        else ("No Conflicts" if deps else "Ready to Link")
    )
    uh.render_page_header(
        "Task Dependencies",
        "Model prerequisite chains between tasks. Self-links, circular chains, and out-of-order completions are blocked automatically.",
        eyebrow="Dependency Graph",
        badge=badge,
    )

    uh.render_kpi_row(
        [
            ("Total Links", len(deps), "Mapped edges", "indigo"),
            ("Active Blocking", len(active_blocking), "Waiting on prereq", "amber" if active_blocking else "slate"),
            (
                "Deadline Conflicts",
                len(deadline_conflicts),
                "Prereq due late" if deadline_conflicts else "Timeline valid",
                "rose" if deadline_conflicts else "emerald",
            ),
            ("Resolved", len(resolved_links), "Completed", "emerald"),
        ]
    )
    _render_rule_strip()

    # 1. Add Prerequisite Link (FR-06.1, FR-06.3)
    uh.render_section_header(
        "Add Prerequisite Link",
        "Choose a dependent task and the prerequisite that must be completed first.",
    )
    if len(tasks) < 2:
        uh.render_empty_card(
            "Need more tasks",
            "Create at least 2 tasks in 'Courses & Tasks' before linking prerequisites.",
            icon="◇",
        )
    else:
        task_by_label = {
            f"[{t['id']}] {t['course_code']} — {t['title']} (due {t['deadline']}, {t['status']})": t
            for t in tasks
        }
        labels = list(task_by_label.keys())

        with st.form("add_dependency_form"):
            c1, c2 = st.columns(2)
            with c1:
                dep_label = st.selectbox(
                    "Dependent Task (cannot finish first)",
                    labels,
                    index=0,
                    key="dep_task_sel",
                )
            with c2:
                prereq_label = st.selectbox(
                    "Prerequisite Task (must finish first)",
                    labels,
                    index=1 if len(labels) > 1 else 0,
                    key="prereq_task_sel",
                )
            submit_link = st.form_submit_button("Link Dependency", type="primary")

        if submit_link:
            task_id = int(task_by_label[dep_label]["id"])
            prereq_id = int(task_by_label[prereq_label]["id"])
            try:
                with sm.open_app_db() as conn:
                    dependency_service.add_dependency(
                        conn,
                        token,
                        task_id=task_id,
                        prerequisite_task_id=prereq_id,
                    )
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Linked task #{task_id} to prerequisite #{prereq_id}.",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ConflictError, ValidationError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)

    st.divider()

    # 2. Existing Dependency Links & Conflict Radar
    uh.render_section_header(
        f"Existing Dependency Links ({len(deps)})",
        "Inspect prerequisite-to-dependent execution order and spot inverted deadlines.",
    )
    if not deps:
        uh.render_empty_card(
            "No dependencies mapped yet",
            "Use the form above to connect tasks that must be finished in sequence.",
            icon="→",
        )
        return

    if deadline_conflicts:
        uh.render_alert_card(
            f"{len(deadline_conflicts)} Dependency Deadline Conflict(s)",
            "At least one incomplete prerequisite task is due after the task that depends on it. "
            "Adjust task deadlines in 'Courses & Tasks' or remove the link below.",
            severity="high",
        )

    f1, f2, f3 = st.columns([1.4, 1.0, 1.0])
    with f1:
        search_q = st.text_input(
            "Search Links",
            placeholder="Filter by task title or course code...",
            key="dep_search_q",
        )
    with f2:
        status_filter = st.selectbox(
            "Filter by Check",
            ["All Links", "Deadline Conflict", "Blocking", "Resolved"],
            key="dep_status_filter",
        )
    with f3:
        view_mode = st.radio(
            "View Mode",
            ["Flow Cards", "Table View"],
            horizontal=True,
            key="dep_view_mode",
        )

    filtered = deps
    if status_filter != "All Links":
        filtered = [d for d in filtered if _dependency_flag(d) == status_filter]
    if search_q.strip():
        needle = search_q.strip().lower()
        filtered = [
            d
            for d in filtered
            if (
                needle in str(d["task_title"]).lower()
                or needle in str(d["prerequisite_title"]).lower()
                or needle in str(d["task_course_code"]).lower()
                or needle in str(d["prerequisite_course_code"]).lower()
            )
        ]

    if not filtered:
        uh.render_empty_card(
            "No matching links",
            "Try clearing the search box or switching the status check filter.",
            icon="⌕",
        )
    elif view_mode == "Flow Cards":
        _render_flow_cards(filtered)
    else:
        rows = [
            {
                "Dependent Task": f"[{d['task_id']}] {d['task_course_code']} — {d['task_title']}",
                "Task Due": d["task_deadline"],
                "Task Status": d["task_status"],
                "Prerequisite Task": f"[{d['prerequisite_task_id']}] {d['prerequisite_course_code']} — {d['prerequisite_title']}",
                "Prereq Due": d["prerequisite_deadline"],
                "Prereq Status": d["prerequisite_status"],
                "Check": _dependency_flag(d),
            }
            for d in filtered
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    # 3. Remove Link
    with st.expander("Remove a Dependency Link", expanded=False):
        remove_map = {
            f"[{d['task_id']}] {d['task_title']}  depends on  [{d['prerequisite_task_id']}] {d['prerequisite_title']}": (
                int(d["task_id"]),
                int(d["prerequisite_task_id"]),
            )
            for d in deps
        }
        chosen_remove = st.selectbox(
            "Select Link to Remove",
            list(remove_map.keys()),
            key="remove_dep_sel",
        )
        if st.button("Remove Dependency", key="btn_remove_dep"):
            t_id, p_id = remove_map[chosen_remove]
            try:
                with sm.open_app_db() as conn:
                    dependency_service.remove_dependency(
                        conn,
                        token,
                        task_id=t_id,
                        prerequisite_task_id=p_id,
                    )
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Removed link between task #{t_id} and prerequisite #{p_id}.",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)
