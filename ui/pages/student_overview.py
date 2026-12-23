"""Executive SaaS Student Overview & Progress Analytics page (FR-02, FR-03, FR-04, FR-07)."""

from __future__ import annotations

import streamlit as st

from services import analytics_service, conflict_service, task_service, workload_service
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from utils.exceptions import AuthenticationError, AuthorizationError


def _due_label(days_remaining: int) -> tuple[str, str]:
    """Return concise due-date status text and semantic accent."""
    days = int(days_remaining)
    if days < 0:
        return f"{abs(days)}d overdue", "rose"
    if days == 0:
        return "Due today", "rose"
    if days == 1:
        return "Due tomorrow", "amber"
    if days <= 5:
        return f"In {days}d", "amber"
    return f"In {days}d", "slate"


def _render_status_strip(metrics: dict) -> None:
    """Render compact horizontal status summary chips (FR-07.1 explicit Pending)."""
    items = [
        ("Total", metrics["total_tasks"], "slate"),
        ("Completed", metrics["completed_tasks"], "emerald"),
        ("Pending", metrics["pending_tasks"], "amber"),
        ("In Progress", metrics["in_progress_tasks"], "indigo"),
        ("Overdue", metrics["overdue_tasks"], "rose" if metrics["overdue_tasks"] > 0 else "slate"),
    ]
    parts = [
        '<div style="display:flex;gap:0.5rem;flex-wrap:wrap;align-items:center;margin:0.1rem 0 0.85rem 0;">'
    ]
    for label, count, accent in items:
        fg, bg = uh.ACCENT_HEX[accent]
        parts.append(
            f'<span style="display:inline-flex;align-items:center;gap:0.38rem;'
            f'background:#FFFFFF;border:1px solid #E2E8F0;border-radius:999px;'
            f'padding:0.26rem 0.72rem;font-size:0.78rem;color:#475569;'
            f'box-shadow:0 1px 2px rgba(15,23,42,0.03);">'
            f'<span style="width:7px;height:7px;border-radius:999px;background:{fg};"></span>'
            f'<span>{uh._esc(label)}</span>'
            f'<strong style="color:#0F172A;background:{bg};padding:0 0.4rem;'
            f'border-radius:999px;font-variant-numeric:tabular-nums;">{uh._esc(count)}</strong>'
            f'</span>'
        )
    parts.append('</div>')
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_weekly_workload_panel(week_load: dict) -> None:
    """Render visual 7-day workload meter bars with capacity comparison."""
    uh.render_section_header(
        "7-Day Workload Pulse",
        f"{week_load['week_start']} to {week_load['week_end']} — due task effort vs. daily capacity.",
    )
    if week_load["is_week_overloaded"]:
        uh.render_alert_card(
            f"Weekly Overload — {len(week_load['overloaded_days'])} overloaded day(s)",
            f"{uh.format_hours(week_load['total_planned_hours'])} due against "
            f"{uh.format_hours(week_load['total_available_hours'])} available capacity.",
            severity="high",
        )
    else:
        uh.render_alert_card(
            "Capacity Healthy This Week",
            f"{uh.format_hours(week_load['total_planned_hours'])} due against "
            f"{uh.format_hours(week_load['total_available_hours'])} available capacity.",
            severity="info",
        )

    meter_rows: list[dict] = []
    for day in week_load["days"]:
        due_h = float(day["due_hours"])
        cap_h = float(day["available_hours"])
        due_count = int(day["due_task_count"])
        short_day = str(day["day_name"])[:3]
        label = f"{short_day} · {day['date']} ({due_count} task{'s' if due_count != 1 else ''})"

        if cap_h <= 0 and due_h > 0:
            pct, accent, badge = 100.0, "rose", "No Cap"
        elif cap_h <= 0 and due_h <= 0:
            pct, accent, badge = 0.0, "slate", "Rest"
        else:
            ratio = (due_h / cap_h) * 100.0
            pct = min(ratio, 100.0)
            if day["is_overloaded"]:
                accent, badge = "rose", f"+{float(day['excess_hours']):.1f}h"
            elif ratio >= 80.0:
                accent, badge = "amber", "Tight"
            elif due_h > 0:
                accent, badge = "emerald", "OK"
            else:
                accent, badge = "slate", "Open"

        meter_rows.append(
            {
                "label": label,
                "right_text": f"{due_h:.1f}h / {cap_h:.1f}h",
                "pct": pct,
                "accent": accent,
                "badge_text": badge,
            }
        )
    uh.render_meter_bars(meter_rows)


def _render_conflict_panel(conflicts: dict) -> None:
    """Render compact 4-category conflict breakdown and top alert cards."""
    uh.render_section_header(
        "Active Conflict Radar",
        "Automated 14-day scan across capacity, clusters, prep time, and dependencies.",
    )
    categories = (
        ("Overloaded Days", "overloaded_days", "high"),
        ("Deadline Clusters (48h)", "deadline_clusters", "medium"),
        ("Insufficient Prep Time", "insufficient_prep_time", "high"),
        ("Dependency Conflicts", "dependency_conflicts", "high"),
    )

    parts = ['<div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;margin-bottom:0.65rem;">']
    for label, key, sev in categories:
        cnt = len(conflicts[key])
        accent = "slate" if cnt == 0 else ("rose" if sev == "high" else "amber")
        fg, bg = uh.ACCENT_HEX[accent]
        parts.append(
            f'<div style="background:#FFFFFF;border:1px solid #E2E8F0;border-radius:12px;'
            f'padding:0.65rem 0.8rem;box-shadow:0 1px 2px rgba(15,23,42,0.03);">'
            f'<div style="font-size:0.72rem;font-weight:600;color:#64748B;">{uh._esc(label)}</div>'
            f'<div style="display:flex;align-items:center;justify-content:space-between;margin-top:0.2rem;">'
            f'<span style="font-size:1.35rem;font-weight:800;color:#0F172A;font-variant-numeric:tabular-nums;">{cnt}</span>'
            f'<span class="sb-pill" style="color:{fg};background:{bg};">'
            f'{"Clear" if cnt == 0 else "Alert"}</span>'
            f'</div></div>'
        )
    parts.append('</div>')
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)

    if conflicts["total_conflicts"] == 0:
        uh.render_alert_card(
            "All Clear",
            "No deadline, capacity, or dependency conflicts detected in the next 14 days.",
            severity="info",
        )
        return

    shown = 0
    for label, key, sev in categories:
        for item in conflicts[key]:
            if shown >= 3:
                break
            uh.render_alert_card(label, item["message"], severity=sev)
            shown += 1
        if shown >= 3:
            break

    with st.expander(f"Inspect all conflict details ({conflicts['total_conflicts']})", expanded=False):
        for label, key, sev in categories:
            items = conflicts[key]
            if not items:
                continue
            st.markdown(f"**{label} ({len(items)})**")
            for item in items[:5]:
                uh.render_alert_card(label, item["message"], severity=sev)
            if len(items) > 5:
                st.caption(f"...and {len(items) - 5} more in this category.")


def _render_priority_cards(active_tasks: list[dict]) -> None:
    """Render scannable priority cards with U/I/E breakdown chips."""
    uh.render_section_header(
        "Top Priority Focus",
        "Ranked live by weighted Urgency (50%), Importance (35%), and Effort (15%).",
    )
    if not active_tasks:
        uh.render_empty_card(
            "All caught up!",
            "Every task in your workspace is marked Completed.",
            icon="✓",
        )
        return

    top_tasks = active_tasks[:6]
    parts: list[str] = []
    for t in top_tasks:
        score = float(t["priority_score"])
        p_accent = uh.priority_accent(score)
        p_fg, p_bg = uh.ACCENT_HEX[p_accent]
        due_text, due_accent = _due_label(int(t.get("days_remaining", 0)))
        status_pill = uh.pill_html(t["status"], uh.status_accent(t["status"]))
        due_pill = uh.pill_html(due_text, due_accent)
        lvl_text = uh.priority_label(score)

        parts.extend(
            [
                f'<div class="sb-card" style="border-left:4px solid {p_fg};padding:0.85rem 1rem;">',
                '<div class="sb-card-row">',
                '<div style="min-width:220px;flex:1;">',
                '<div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.28rem;">',
                f'<span class="sb-chip">{uh._esc(t["course_code"])}</span>',
                status_pill,
                due_pill,
                '</div>',
                f'<div class="sb-card-title">{uh._esc(t["title"])}</div>',
                '<div class="sb-card-meta" style="display:flex;gap:0.55rem;flex-wrap:wrap;align-items:center;">',
                f'<span>Due {uh._esc(t["deadline"])}</span>',
                '<span>·</span>',
                f'<span>{float(t["remaining_effort"]):.1f}h remaining</span>',
                '<span>·</span>',
                f'<span class="sb-chip">U {float(t["urgency"]):.0f}</span>',
                f'<span class="sb-chip">I {float(t["importance_norm"]):.0f}</span>',
                f'<span class="sb-chip">E {float(t["effort_norm"]):.0f}</span>',
                '</div></div>',
                '<div style="text-align:right;min-width:86px;">',
                f'<div style="display:inline-block;padding:0.32rem 0.68rem;border-radius:11px;'
                f'background:{p_bg};color:{p_fg};font-size:1.15rem;font-weight:800;'
                f'font-variant-numeric:tabular-nums;line-height:1.1;">{score:.1f}</div>',
                f'<div style="font-size:0.7rem;font-weight:700;color:{p_fg};text-transform:uppercase;'
                f'letter-spacing:0.05em;margin-top:0.22rem;">{uh._esc(lvl_text)}</div>',
                '</div></div></div>',
            ]
        )
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)

    if len(active_tasks) > 6:
        with st.expander(f"View full active task table ({len(active_tasks)} tasks)", expanded=False):
            rows = [
                {
                    "Course": t["course_code"],
                    "Task": t["title"],
                    "Deadline": t["deadline"],
                    "Status": t["status"],
                    "Remaining (h)": t["remaining_effort"],
                    "Score": t["priority_score"],
                    "Level": uh.priority_label(t["priority_score"]),
                    "U / I / E": f"{t['urgency']:.0f} / {t['importance_norm']:.0f} / {t['effort_norm']:.0f}",
                }
                for t in active_tasks
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)


def _render_course_progress(breakdown: list[dict]) -> None:
    """Render visual per-course progress bars in a 2-column grid."""
    uh.render_section_header(
        "Course Progress Breakdown",
        "Completion status and remaining effort derived live from each course's tasks.",
    )
    if not breakdown:
        uh.show_empty_state("No courses configured yet.")
        return

    col_a, col_b = st.columns(2, gap="medium")
    for idx, c in enumerate(breakdown):
        pct = float(c["completion_percentage"])
        overdue = int(c["overdue_tasks"])
        accent = "rose" if overdue > 0 else ("emerald" if pct >= 80 else "indigo")
        badge = f"{overdue} overdue" if overdue > 0 else f"{pct:.0f}%"
        row = {
            "label": f"{c['course_code']} — {c['course_name']}",
            "right_text": (
                f"{c['completed_tasks']}/{c['total_tasks']} done · "
                f"{float(c['remaining_workload_hours']):.1f}h left"
            ),
            "pct": pct,
            "accent": accent,
            "badge_text": badge,
        }
        with (col_a if idx % 2 == 0 else col_b):
            uh.render_meter_bars([row])

    with st.expander("View course metrics table", expanded=False):
        course_rows = [
            {
                "Code": c["course_code"],
                "Course": c["course_name"],
                "Total": c["total_tasks"],
                "Completed": c["completed_tasks"],
                "Pending": c["pending_tasks"],
                "Overdue": c["overdue_tasks"],
                "Remaining (h)": c["remaining_workload_hours"],
                "Progress (%)": c["completion_percentage"],
            }
            for c in breakdown
        ]
        st.dataframe(course_rows, use_container_width=True, hide_index=True)


def render() -> None:
    """Render executive student overview with live KPIs, load bars, alerts, and priorities."""
    token = sm.get_token(st.session_state)
    username = sm.get_username(st.session_state) or "Student"
    try:
        with sm.open_app_db() as conn:
            metrics = analytics_service.get_student_metrics(conn, token)
            breakdown = analytics_service.get_course_breakdown(conn, token)
            week_load = workload_service.analyze_week(conn, token, mode="due")
            conflicts = conflict_service.detect_conflicts(conn, token, horizon_days=14)
            ranked_tasks = task_service.list_tasks(
                conn, token, refresh_scores=True, completed_last=True
            )
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return
    except AuthorizationError as exc:
        uh.show_error(exc)
        return
    except Exception as exc:
        uh.show_error(exc)
        return

    badge = (
        f"{conflicts['total_conflicts']} Conflict Alert(s)"
        if conflicts["total_conflicts"] > 0
        else "Schedule Clear"
    )
    uh.render_page_header(
        "Overview & Analytics",
        f"Live snapshot for {username} — workload capacity, deadline risks, and highest-priority tasks.",
        eyebrow="Student Workspace",
        badge=badge,
    )

    # 1. Elevated KPI Cards (FR-07)
    uh.render_kpi_row(
        [
            (
                "Completion",
                f"{metrics['completion_percentage']:.1f}%",
                f"{metrics['completed_tasks']}/{metrics['total_tasks']} done",
                "indigo",
            ),
            (
                "Pending",
                metrics["pending_tasks"],
                f"{metrics['in_progress_tasks']} in progress",
                "amber",
            ),
            (
                "Overdue",
                metrics["overdue_tasks"],
                "Needs focus" if metrics["overdue_tasks"] > 0 else "On track",
                "rose" if metrics["overdue_tasks"] > 0 else "emerald",
            ),
            (
                "Remaining Effort",
                uh.format_hours(metrics["remaining_workload_hours"]),
                f"{float(metrics['total_estimated_hours']):.1f}h total",
                "emerald",
            ),
            (
                "Conflicts (14d)",
                conflicts["total_conflicts"],
                "Review radar" if conflicts["total_conflicts"] > 0 else "Clear",
                "rose" if conflicts["total_conflicts"] > 0 else "slate",
            ),
        ]
    )

    uh.render_progress_bar(
        metrics["completion_percentage"],
        label="Overall Coursework Completion",
        sublabel=(
            f"{metrics['completed_tasks']} of {metrics['total_tasks']} tasks · "
            f"{metrics['completion_percentage']:.1f}%"
        ),
        accent="emerald" if metrics["completion_percentage"] >= 80 else "indigo",
    )
    _render_status_strip(metrics)

    if metrics["total_tasks"] == 0:
        uh.render_empty_card(
            "Start planning your semester",
            "Open 'Courses & Tasks' in the sidebar to add your first course and assignment.",
            icon="＋",
        )
        return

    # 2. Weekly Workload Bars & Conflict Radar (FR-03, FR-04)
    col_left, col_right = st.columns([1.32, 1.0], gap="large")
    with col_left:
        _render_weekly_workload_panel(week_load)
    with col_right:
        _render_conflict_panel(conflicts)

    st.divider()

    # 3. Top Priority Active Task Cards (FR-02)
    active_tasks = [t for t in ranked_tasks if t["status"] != "Completed"]
    _render_priority_cards(active_tasks)

    st.divider()

    # 4. Per-Course Progress Meter Bars (FR-07)
    _render_course_progress(breakdown)
