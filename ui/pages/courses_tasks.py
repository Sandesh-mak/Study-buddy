"""SaaS Courses & Tasks CRUD workspace with priority cards, search, and filters (FR-01, FR-02, FR-06)."""

from __future__ import annotations

from datetime import date

import streamlit as st

from services import course_service, task_service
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

DEFAULT_CARD_LIMIT = 12


def _load_data(token: str | None) -> tuple[list[dict], list[dict]] | None:
    try:
        with sm.open_app_db() as conn:
            courses = course_service.list_courses(conn, token)
            tasks = task_service.list_tasks(
                conn, token, refresh_scores=True, completed_last=True
            )
        return courses, tasks
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return None
    except (AuthorizationError, Exception) as exc:
        uh.show_error(exc)
        return None


def _due_badge(days_remaining: int, status: str) -> tuple[str, str]:
    """Map days remaining and status to concise pill text and semantic accent."""
    if status == "Completed":
        return "Done", "emerald"
    days = int(days_remaining)
    if days < 0:
        return f"{abs(days)}d overdue", "rose"
    if days == 0:
        return "Due today", "rose"
    if days == 1:
        return "Tomorrow", "amber"
    if days <= 5:
        return f"In {days}d", "amber"
    return f"In {days}d", "slate"


def _render_course_cards(courses: list[dict], tasks: list[dict]) -> None:
    """Render 2-column course cards with live progress bars derived from loaded tasks."""
    stats_by_course: dict[int, dict[str, float | int]] = {}
    for c in courses:
        stats_by_course[int(c["id"])] = {
            "total": 0,
            "done": 0,
            "overdue": 0,
            "rem_hours": 0.0,
        }

    for t in tasks:
        cid = int(t["course_id"])
        bucket = stats_by_course.get(cid)
        if bucket is None:
            continue
        bucket["total"] = int(bucket["total"]) + 1
        if t["status"] == "Completed":
            bucket["done"] = int(bucket["done"]) + 1
        else:
            bucket["rem_hours"] = float(bucket["rem_hours"]) + float(t["remaining_effort"])
            if int(t.get("days_remaining", 0)) < 0:
                bucket["overdue"] = int(bucket["overdue"]) + 1

    col_a, col_b = st.columns(2, gap="medium")
    for idx, c in enumerate(courses):
        cid = int(c["id"])
        st_info = stats_by_course[cid]
        total = int(st_info["total"])
        done = int(st_info["done"])
        overdue = int(st_info["overdue"])
        rem_h = float(st_info["rem_hours"])
        pct = round((done / total) * 100.0, 1) if total > 0 else 0.0

        accent = "rose" if overdue > 0 else ("emerald" if (total > 0 and done == total) else "indigo")
        fg, _ = uh.ACCENT_HEX[accent]
        badge = f"{overdue} overdue" if overdue > 0 else (f"{pct:.0f}% done" if total > 0 else "No tasks")

        parts = [
            f'<div class="sb-card" style="border-top:3.5px solid {fg};padding:0.95rem 1.08rem;">',
            '<div class="sb-card-row" style="margin-bottom:0.45rem;">',
            '<div style="min-width:160px;flex:1;">',
            f'<span class="sb-chip" style="margin-bottom:0.28rem;">{uh._esc(c["course_code"])}</span>',
            f'<div class="sb-card-title">{uh._esc(c["course_name"])}</div>',
            '</div>',
            uh.pill_html(badge, accent),
            '</div>',
            '<div class="sb-meter-track" style="margin:0.45rem 0;">',
            f'<div class="sb-meter-fill" style="width:{pct:.1f}%;background:{fg};"></div>',
            '</div>',
            '<div class="sb-card-meta" style="display:flex;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">',
            f'<span>{done}/{total} tasks completed</span>',
            f'<span>{rem_h:.1f}h remaining</span>',
            '</div></div>',
        ]
        with (col_a if idx % 2 == 0 else col_b):
            st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_courses_tab(token: str | None, courses: list[dict], tasks: list[dict]) -> None:
    uh.render_section_header(
        "Add New Course",
        "Register courses to organize assignments, deadlines, and priority scores.",
    )
    with st.form("add_course_form", clear_on_submit=True):
        c1, c2 = st.columns([1, 2])
        with c1:
            new_code = st.text_input("Course Code", placeholder="e.g., SE-301")
        with c2:
            new_name = st.text_input("Course Name", placeholder="e.g., Software Engineering")
        add_btn = st.form_submit_button("Add Course", type="primary")

    if add_btn:
        try:
            with sm.open_app_db() as conn:
                created = course_service.create_course(
                    conn, token, course_code=new_code, course_name=new_name
                )
            sm.set_flash(
                st.session_state,
                "success",
                f"Course '{created['course_code']}' added.",
            )
            st.rerun()
        except AuthenticationError as exc:
            sm.expire_and_redirect(str(exc))
            return
        except (ValidationError, ConflictError, AuthorizationError) as exc:
            uh.show_error(exc)
        except Exception as exc:
            uh.show_error(exc)

    st.divider()
    uh.render_section_header(
        f"Your Courses ({len(courses)})",
        "Live task completion and remaining effort across each registered course.",
    )
    if not courses:
        uh.render_empty_card(
            "No courses yet",
            "Create your first course above to start adding academic tasks.",
            icon="＋",
        )
        return

    _render_course_cards(courses, tasks)

    with st.expander("Edit or Delete a Course", expanded=False):
        options = {f"{c['course_code']} — {c['course_name']}": c for c in courses}
        selected_label = st.selectbox("Select Course", list(options.keys()), key="edit_course_sel")
        selected = options[selected_label]
        sel_id = int(selected["id"])

        with st.form(f"edit_course_form_{sel_id}"):
            e1, e2 = st.columns([1, 2])
            with e1:
                edit_code = st.text_input(
                    "Course Code",
                    value=selected["course_code"],
                    key=f"edit_course_code_{sel_id}",
                )
            with e2:
                edit_name = st.text_input(
                    "Course Name",
                    value=selected["course_name"],
                    key=f"edit_course_name_{sel_id}",
                )
            save_course = st.form_submit_button("Save Changes", type="primary")

        if save_course:
            try:
                with sm.open_app_db() as conn:
                    course_service.update_course(
                        conn,
                        token,
                        sel_id,
                        course_code=edit_code,
                        course_name=edit_name,
                    )
                sm.set_flash(st.session_state, "success", "Course updated.")
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ValidationError, ConflictError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)

        st.caption("Warning: deleting a course also deletes its tasks and linked dependencies.")
        confirm_del = st.checkbox(
            f"Confirm delete {selected['course_code']}",
            key=f"confirm_del_course_{sel_id}",
        )
        if st.button(
            "Delete Course",
            key=f"btn_del_course_{sel_id}",
            disabled=not confirm_del,
        ):
            try:
                with sm.open_app_db() as conn:
                    course_service.delete_course(conn, token, sel_id)
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Deleted course '{selected['course_code']}'.",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)


def _render_task_cards(tasks: list[dict]) -> None:
    """Render scannable SaaS task cards with priority score and U/I/E chips."""
    parts: list[str] = []
    for t in tasks:
        score = float(t["priority_score"])
        p_accent = "slate" if t["status"] == "Completed" else uh.priority_accent(score)
        p_fg, p_bg = uh.ACCENT_HEX[p_accent]
        due_text, due_accent = _due_badge(int(t.get("days_remaining", 0)), str(t["status"]))
        status_pill = uh.pill_html(t["status"], uh.status_accent(t["status"]))
        due_pill = uh.pill_html(due_text, due_accent)
        lvl = "Completed" if t["status"] == "Completed" else uh.priority_label(score)

        parts.extend(
            [
                f'<div class="sb-card" style="border-left:4px solid {p_fg};padding:0.8rem 1rem;">',
                '<div class="sb-card-row">',
                '<div style="min-width:220px;flex:1;">',
                '<div style="display:flex;align-items:center;gap:0.42rem;flex-wrap:wrap;margin-bottom:0.25rem;">',
                f'<span class="sb-chip">#{uh._esc(t["id"])}</span>',
                f'<span class="sb-chip">{uh._esc(t["course_code"])}</span>',
                status_pill,
                due_pill,
                '</div>',
                f'<div class="sb-card-title">{uh._esc(t["title"])}</div>',
                '<div class="sb-card-meta" style="display:flex;gap:0.5rem;flex-wrap:wrap;align-items:center;">',
                f'<span>Due {uh._esc(t["deadline"])}</span>',
                '<span>·</span>',
                f'<span>Imp {uh._esc(t["importance"])}/5</span>',
                '<span>·</span>',
                f'<span>{float(t["remaining_effort"]):.1f}h / {float(t["estimated_effort"]):.1f}h left</span>',
                '<span>·</span>',
                f'<span class="sb-chip">U {float(t["urgency"]):.0f}</span>',
                f'<span class="sb-chip">I {float(t["importance_norm"]):.0f}</span>',
                f'<span class="sb-chip">E {float(t["effort_norm"]):.0f}</span>',
                '</div></div>',
                '<div style="text-align:right;min-width:86px;">',
                f'<div style="display:inline-block;padding:0.28rem 0.62rem;border-radius:10px;'
                f'background:{p_bg};color:{p_fg};font-size:1.1rem;font-weight:800;'
                f'font-variant-numeric:tabular-nums;line-height:1.1;">{score:.1f}</div>',
                f'<div style="font-size:0.69rem;font-weight:700;color:{p_fg};text-transform:uppercase;'
                f'letter-spacing:0.05em;margin-top:0.2rem;">{uh._esc(lvl)}</div>',
                '</div></div></div>',
            ]
        )
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_tasks_tab(token: str | None, courses: list[dict], tasks: list[dict]) -> None:
    if not courses:
        uh.render_empty_card(
            "Add a course first",
            "Switch to the 'Courses' tab and register at least one course before creating tasks.",
            icon="◇",
        )
        return

    course_by_label = {f"{c['course_code']} — {c['course_name']}": c for c in courses}
    course_labels = list(course_by_label.keys())

    with st.expander("Add New Task", expanded=not bool(tasks)):
        with st.form("add_task_form", clear_on_submit=True):
            t_col1, t_col2 = st.columns([2, 1])
            with t_col1:
                title = st.text_input("Task Title", placeholder="e.g., Assignment 2: ERD Diagram")
            with t_col2:
                sel_course_label = st.selectbox("Course", course_labels)

            m1, m2, m3, m4 = st.columns(4)
            with m1:
                deadline = st.date_input("Deadline", value=date.today())
            with m2:
                importance = st.slider("Importance (1-5)", min_value=1, max_value=5, value=3)
            with m3:
                est_effort = st.number_input(
                    "Estimated Effort (h)",
                    min_value=0.5,
                    max_value=200.0,
                    value=2.0,
                    step=0.5,
                )
            with m4:
                status = st.selectbox("Status", list(task_service.VALID_STATUSES))

            create_btn = st.form_submit_button("Create Task", type="primary")

        if create_btn:
            try:
                course_id = int(course_by_label[sel_course_label]["id"])
                with sm.open_app_db() as conn:
                    created = task_service.create_task(
                        conn,
                        token,
                        course_id=course_id,
                        title=title,
                        deadline=deadline,
                        importance=int(importance),
                        estimated_effort=float(est_effort),
                        status=status,
                    )
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Task '{created['title']}' added (Priority: {created['priority_score']:.2f}).",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ValidationError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)

    uh.render_section_header(
        "Prioritized Task List",
        "Search, filter, and switch between priority cards or full data table.",
    )
    if not tasks:
        uh.render_empty_card(
            "No tasks recorded",
            "Use 'Add New Task' above to add your first assignment, quiz, or project milestone.",
            icon="＋",
        )
        return

    # Search, Filter & View Controls
    f1, f2, f3 = st.columns([1.4, 1.2, 1.0])
    with f1:
        search_q = st.text_input(
            "Search Tasks",
            placeholder="Filter by title or course code...",
            key="task_search_q",
        )
    with f2:
        filter_course = st.selectbox(
            "Filter by Course",
            ["All Courses"] + course_labels,
            key="task_filter_course",
        )
    with f3:
        filter_status = st.selectbox(
            "Filter by Status",
            ["All Statuses"] + list(task_service.VALID_STATUSES),
            key="task_filter_status",
        )

    filtered = tasks
    if filter_course != "All Courses":
        cid = int(course_by_label[filter_course]["id"])
        filtered = [t for t in filtered if int(t["course_id"]) == cid]
    if filter_status != "All Statuses":
        filtered = [t for t in filtered if t["status"] == filter_status]
    if search_q.strip():
        needle = search_q.strip().lower()
        filtered = [
            t
            for t in filtered
            if needle in str(t["title"]).lower() or needle in str(t["course_code"]).lower()
        ]

    if not filtered:
        uh.render_empty_card(
            "No matching tasks",
            "Try clearing your search query or adjusting the course and status filters.",
            icon="⌕",
        )
        return

    v1, v2 = st.columns([2, 1])
    with v1:
        view_mode = st.radio(
            "Display Mode",
            ["Priority Cards", "Table View"],
            horizontal=True,
            label_visibility="collapsed",
            key="task_view_mode",
        )
    with v2:
        st.caption(f"Showing **{len(filtered)}** of **{len(tasks)}** task(s)")

    if view_mode == "Priority Cards":
        show_all = False
        if len(filtered) > DEFAULT_CARD_LIMIT:
            show_all = st.checkbox(
                f"Show all {len(filtered)} matching cards",
                value=False,
                key="tasks_show_all_cards",
            )
        visible_tasks = filtered if show_all else filtered[:DEFAULT_CARD_LIMIT]
        _render_task_cards(visible_tasks)
        if not show_all and len(filtered) > DEFAULT_CARD_LIMIT:
            st.caption(
                f"Displaying top {DEFAULT_CARD_LIMIT} of {len(filtered)} task(s). "
                "Toggle above or switch to Table View to inspect all rows."
            )
    else:
        table_rows = [
            {
                "ID": t["id"],
                "Course": t["course_code"],
                "Task": t["title"],
                "Deadline": t["deadline"],
                "Status": t["status"],
                "Imp": t["importance"],
                "Est (h)": t["estimated_effort"],
                "Rem (h)": t["remaining_effort"],
                "Score": t["priority_score"],
                "Level": uh.priority_label(t["priority_score"]),
                "U / I / E": f"{t['urgency']:.0f} / {t['importance_norm']:.0f} / {t['effort_norm']:.0f}",
            }
            for t in filtered
        ]
        st.dataframe(table_rows, use_container_width=True, hide_index=True)

    st.divider()
    uh.render_section_header(
        "Manage Selected Task",
        "Update status quickly or edit full details. Prerequisite completion and reopen rules are enforced automatically.",
    )
    task_map = {
        f"[{t['id']}] {t['course_code']} — {t['title']} ({t['status']})": t
        for t in filtered
    }
    chosen_label = st.selectbox("Select Task", list(task_map.keys()), key="manage_task_sel")
    chosen = task_map[chosen_label]
    chosen_id = int(chosen["id"])

    c_score = float(chosen["priority_score"])
    c_accent = "slate" if chosen["status"] == "Completed" else uh.priority_accent(c_score)
    c_fg, _ = uh.ACCENT_HEX[c_accent]
    summary_parts = [
        f'<div class="sb-card" style="border-left:4px solid {c_fg};padding:0.7rem 0.95rem;">',
        '<div class="sb-card-row" style="align-items:center;">',
        '<div>',
        f'<div class="sb-card-title">{uh._esc(chosen["title"])}</div>',
        f'<div class="sb-card-meta">{uh._esc(chosen["course_code"])} · Due {uh._esc(chosen["deadline"])} · '
        f'{float(chosen["remaining_effort"]):.1f}h remaining</div>',
        '</div>',
        '<div style="display:flex;gap:0.4rem;align-items:center;flex-wrap:wrap;">',
        uh.pill_html(chosen["status"], uh.status_accent(chosen["status"])),
        uh.pill_html(f"Score {c_score:.1f}", c_accent),
        '</div></div></div>',
    ]
    st.markdown(uh._html_block(summary_parts), unsafe_allow_html=True)

    q1, q2 = st.columns([2, 1])
    with q1:
        status_list = list(task_service.VALID_STATUSES)
        quick_status = st.selectbox(
            "Quick Status Change",
            status_list,
            index=status_list.index(chosen["status"]),
            key=f"quick_status_{chosen_id}",
        )
    with q2:
        st.write("")
        st.write("")
        if st.button("Update Status", key=f"btn_quick_status_{chosen_id}", type="primary", use_container_width=True):
            try:
                with sm.open_app_db() as conn:
                    task_service.update_status(conn, token, chosen_id, quick_status)
                sm.set_flash(
                    st.session_state,
                    "success",
                    f"Task status changed to '{quick_status}'.",
                )
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ConflictError, ValidationError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)

    with st.expander("Edit Full Task Details or Delete", expanded=False):
        current_course_idx = 0
        for idx, c in enumerate(courses):
            if int(c["id"]) == int(chosen["course_id"]):
                current_course_idx = idx
                break

        max_effort = max(200.0, float(chosen["estimated_effort"]))
        with st.form(f"edit_task_form_{chosen_id}"):
            ec1, ec2 = st.columns([2, 1])
            with ec1:
                e_title = st.text_input(
                    "Task Title",
                    value=chosen["title"],
                    key=f"edit_title_{chosen_id}",
                )
            with ec2:
                e_course_label = st.selectbox(
                    "Course",
                    course_labels,
                    index=current_course_idx,
                    key=f"edit_course_{chosen_id}",
                )

            em1, em2, em3, em4 = st.columns(4)
            with em1:
                e_deadline = st.date_input(
                    "Deadline",
                    value=parse_iso_date(chosen["deadline"]),
                    key=f"edit_deadline_{chosen_id}",
                )
            with em2:
                e_imp = st.slider(
                    "Importance (1-5)",
                    min_value=1,
                    max_value=5,
                    value=int(chosen["importance"]),
                    key=f"edit_imp_{chosen_id}",
                )
            with em3:
                e_est = st.number_input(
                    "Estimated Effort (h)",
                    min_value=0.5,
                    max_value=max_effort,
                    value=float(chosen["estimated_effort"]),
                    step=0.5,
                    key=f"edit_est_{chosen_id}",
                )
            with em4:
                e_rem = st.number_input(
                    "Remaining Effort (h)",
                    min_value=0.0,
                    max_value=max_effort,
                    value=float(chosen["remaining_effort"]),
                    step=0.5,
                    key=f"edit_rem_{chosen_id}",
                )

            e_status = st.selectbox(
                "Status",
                list(task_service.VALID_STATUSES),
                index=list(task_service.VALID_STATUSES).index(chosen["status"]),
                key=f"edit_status_{chosen_id}",
            )
            save_task = st.form_submit_button("Save Task Changes", type="primary")

        if save_task:
            try:
                with sm.open_app_db() as conn:
                    task_service.update_task(
                        conn,
                        token,
                        chosen_id,
                        course_id=int(course_by_label[e_course_label]["id"]),
                        title=e_title,
                        deadline=e_deadline,
                        importance=int(e_imp),
                        estimated_effort=float(e_est),
                        remaining_effort=float(e_rem),
                        status=e_status,
                    )
                sm.set_flash(st.session_state, "success", "Task updated.")
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (ConflictError, ValidationError, NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)

        confirm_del_task = st.checkbox(
            f"Confirm delete task #{chosen_id}",
            key=f"confirm_del_task_{chosen_id}",
        )
        if st.button(
            "Delete Task",
            key=f"btn_del_task_{chosen_id}",
            disabled=not confirm_del_task,
        ):
            try:
                with sm.open_app_db() as conn:
                    task_service.delete_task(conn, token, chosen_id)
                sm.set_flash(st.session_state, "success", f"Task #{chosen_id} deleted.")
                st.rerun()
            except AuthenticationError as exc:
                sm.expire_and_redirect(str(exc))
                return
            except (NotFoundError, AuthorizationError) as exc:
                uh.show_error(exc)
            except Exception as exc:
                uh.show_error(exc)


def render() -> None:
    """Render SaaS Courses and Tasks CRUD management workspace."""
    token = sm.get_token(st.session_state)
    loaded = _load_data(token)
    if loaded is None:
        return
    courses, tasks = loaded

    total_tasks = len(tasks)
    completed_cnt = sum(1 for t in tasks if t["status"] == "Completed")
    pending_cnt = sum(1 for t in tasks if t["status"] == "Pending")
    active_cnt = total_tasks - completed_cnt
    rem_hours = sum(float(t["remaining_effort"]) for t in tasks if t["status"] != "Completed")
    comp_pct = round((completed_cnt / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0

    uh.render_page_header(
        "Courses & Tasks",
        "Manage your courses, search and prioritize assignments, and update task progress effortlessly.",
        eyebrow="Academic Workspace",
        badge=f"{len(courses)} Course(s) · {active_cnt} Active",
    )

    uh.render_kpi_row(
        [
            ("Courses", len(courses), "Registered", "indigo"),
            ("Active Tasks", active_cnt, f"{pending_cnt} pending", "amber"),
            ("Completed", completed_cnt, f"{comp_pct:.1f}% done", "emerald"),
            ("Remaining Effort", uh.format_hours(rem_hours), "Incomplete work", "slate"),
        ]
    )

    tab_tasks, tab_courses = st.tabs(
        [f"Tasks ({total_tasks})", f"Courses ({len(courses)})"]
    )
    with tab_tasks:
        _render_tasks_tab(token, courses, tasks)
    with tab_courses:
        _render_courses_tab(token, courses, tasks)
