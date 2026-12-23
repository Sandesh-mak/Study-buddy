"""SaaS Availability, Workload Analysis, Conflicts & Study Schedule page (FR-03, FR-04, FR-05)."""

from __future__ import annotations

from datetime import date

import streamlit as st

from services import conflict_service, scheduler_service, workload_service
from ui.components import session_manager as sm
from ui.components import ui_helpers as uh
from utils.exceptions import AuthenticationError, AuthorizationError, ValidationError
from utils.time_helpers import DAY_NAMES, parse_iso_date


def _summarize_daily_allocations(
    allocations: list[dict], avail_map: dict[int, float]
) -> list[dict]:
    """Aggregate allocated hours per study_date against configured weekday capacity."""
    totals: dict[str, dict] = {}
    for block in allocations:
        day_iso = str(block["study_date"])
        entry = totals.setdefault(
            day_iso,
            {"blocks": 0, "allocated_hours": 0.0},
        )
        entry["blocks"] += 1
        entry["allocated_hours"] = round(
            entry["allocated_hours"] + float(block["allocated_hours"]), 2
        )

    rows: list[dict] = []
    for day_iso in sorted(totals.keys()):
        day_obj = parse_iso_date(day_iso)
        cap = float(avail_map.get(day_obj.weekday(), 0.0))
        alloc = float(totals[day_iso]["allocated_hours"])
        rows.append(
            {
                "Date": day_iso,
                "Day": DAY_NAMES[day_obj.weekday()],
                "Sessions": totals[day_iso]["blocks"],
                "Allocated (h)": alloc,
                "Capacity (h)": cap,
                "Status": "Over Capacity" if alloc > cap + 1e-6 else "Within Capacity",
            }
        )
    return rows


def _render_daily_capacity_bars(daily_rows: list[dict]) -> None:
    """Render visual daily allocated-vs-capacity meter bars."""
    meter_rows: list[dict] = []
    for r in daily_rows:
        alloc = float(r["Allocated (h)"])
        cap = float(r["Capacity (h)"])
        sessions = int(r["Sessions"])
        short_day = str(r["Day"])[:3]
        label = f"{short_day} · {r['Date']} ({sessions} session{'s' if sessions != 1 else ''})"

        if cap <= 0 and alloc > 0:
            pct, accent, badge = 100.0, "rose", "No Cap"
        elif cap <= 0:
            pct, accent, badge = 0.0, "slate", "Rest"
        else:
            ratio = (alloc / cap) * 100.0
            pct = min(ratio, 100.0)
            if alloc > cap + 1e-6:
                accent, badge = "rose", f"+{alloc - cap:.1f}h"
            elif ratio >= 85.0:
                accent, badge = "amber", "Full"
            else:
                accent, badge = "emerald", "OK"

        meter_rows.append(
            {
                "label": label,
                "right_text": f"{alloc:.2f}h / {cap:.2f}h",
                "pct": pct,
                "accent": accent,
                "badge_text": badge,
            }
        )
    uh.render_meter_bars(meter_rows)


def _render_schedule_timeline(allocations: list[dict], avail_map: dict[int, float]) -> None:
    """Render study session blocks grouped by study_date as scannable timeline cards."""
    grouped: dict[str, list[dict]] = {}
    for block in allocations:
        grouped.setdefault(str(block["study_date"]), []).append(block)

    for day_iso in sorted(grouped.keys()):
        day_blocks = grouped[day_iso]
        day_obj = parse_iso_date(day_iso)
        day_name = DAY_NAMES[day_obj.weekday()]
        day_total = round(sum(float(b["allocated_hours"]) for b in day_blocks), 2)
        day_cap = float(avail_map.get(day_obj.weekday(), 0.0))
        over = day_total > day_cap + 1e-6
        day_accent = "rose" if over else "indigo"

        header_parts = [
            '<div style="display:flex;align-items:center;justify-content:space-between;'
            'gap:0.6rem;flex-wrap:wrap;margin:0.85rem 0 0.4rem 0;padding:0.15rem 0.1rem;">',
            '<div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">',
            f'<span style="font-size:0.96rem;font-weight:700;color:#0F172A;">{uh._esc(day_name)}</span>',
            f'<span class="sb-chip">{uh._esc(day_iso)}</span>',
            f'<span style="font-size:0.79rem;color:#64748B;">{len(day_blocks)} session{"s" if len(day_blocks) != 1 else ""}</span>',
            '</div>',
            uh.pill_html(f"{day_total:.2f}h / {day_cap:.2f}h", day_accent),
            '</div>',
        ]
        st.markdown(uh._html_block(header_parts), unsafe_allow_html=True)

        cards: list[str] = []
        for b in day_blocks:
            score = float(b["priority_score"])
            p_accent = uh.priority_accent(score)
            p_fg, p_bg = uh.ACCENT_HEX[p_accent]
            cards.extend(
                [
                    f'<div class="sb-card" style="border-left:4px solid {p_fg};padding:0.72rem 0.96rem;margin-bottom:0.46rem;">',
                    '<div class="sb-card-row" style="align-items:center;">',
                    '<div style="display:flex;align-items:center;gap:0.65rem;min-width:220px;flex:1;">',
                    '<span style="display:inline-flex;align-items:center;justify-content:center;'
                    'min-width:34px;height:30px;border-radius:8px;background:#EEF2FF;color:#4338CA;'
                    'font-size:0.76rem;font-weight:800;font-variant-numeric:tabular-nums;">'
                    f'S{uh._esc(b["session_index"])}</span>',
                    '<div style="min-width:0;flex:1;">',
                    '<div style="display:flex;align-items:center;gap:0.38rem;flex-wrap:wrap;margin-bottom:0.14rem;">',
                    f'<span class="sb-chip">{uh._esc(b["course_code"])}</span>',
                    uh.pill_html(f"Priority {score:.1f}", p_accent),
                    '</div>',
                    f'<div class="sb-card-title" style="font-size:0.92rem;">{uh._esc(b["task_title"])}</div>',
                    f'<div class="sb-card-meta">Due {uh._esc(b["task_deadline"])}</div>',
                    '</div></div>',
                    f'<div style="padding:0.28rem 0.65rem;border-radius:10px;background:{p_bg};color:{p_fg};'
                    f'font-size:0.92rem;font-weight:800;font-variant-numeric:tabular-nums;white-space:nowrap;">'
                    f'{float(b["allocated_hours"]):.2f}h</div>',
                    '</div></div>',
                ]
            )
        st.markdown(uh._html_block(cards), unsafe_allow_html=True)


def _render_unschedulable_cards(unschedulable: list[dict]) -> None:
    """Render explicit unschedulable task cards so shortfalls are never hidden (BR-04)."""
    uh.render_alert_card(
        f"{len(unschedulable)} Task(s) Could Not Be Fully Scheduled",
        "These tasks exceeded available capacity before their deadline or hit blocking prerequisites.",
        severity="medium",
    )
    parts: list[str] = []
    for u in unschedulable:
        score = float(u["priority_score"])
        p_accent = uh.priority_accent(score)
        fg, bg = uh.ACCENT_HEX["rose"]
        parts.extend(
            [
                f'<div class="sb-card" style="border-left:4px solid {fg};padding:0.8rem 1rem;margin-bottom:0.5rem;">',
                '<div class="sb-card-row">',
                '<div style="min-width:220px;flex:1;">',
                '<div style="display:flex;align-items:center;gap:0.4rem;flex-wrap:wrap;margin-bottom:0.22rem;">',
                f'<span class="sb-chip">{uh._esc(u["course_code"])}</span>',
                uh.pill_html(f"Priority {score:.1f}", p_accent),
                '</div>',
                f'<div class="sb-card-title">{uh._esc(u["task_title"])}</div>',
                f'<div class="sb-card-meta">Due {uh._esc(u["task_deadline"])} · {uh._esc(u["reason"])}</div>',
                '</div>',
                '<div style="text-align:right;min-width:96px;">',
                f'<div style="display:inline-block;padding:0.26rem 0.62rem;border-radius:10px;'
                f'background:{bg};color:{fg};font-size:0.95rem;font-weight:800;font-variant-numeric:tabular-nums;">'
                f'{float(u["remaining_unscheduled_hours"]):.2f}h left</div>',
                '</div></div></div>',
            ]
        )
    st.markdown(uh._html_block(parts), unsafe_allow_html=True)


def _render_schedule_tab(
    token: str | None,
    avail_map: dict[int, float],
    latest_sched: dict,
    session_hours: float,
) -> None:
    uh.render_section_header(
        "Generate Heuristic Study Schedule",
        "Orders eligible tasks by earliest deadline, then highest U/I/E priority, without exceeding daily capacity.",
    )
    total_weekly_cap = round(sum(avail_map.values()), 2)
    if total_weekly_cap <= 0:
        uh.render_alert_card(
            "Zero Weekly Availability Configured",
            "Your weekly capacity is 0.00h. Set daily study hours in 'Availability & Preferences' before generating a schedule.",
            severity="high",
        )

    with st.form("generate_schedule_form"):
        c1, c2, c3 = st.columns([1.8, 2.2, 1.1])
        with c1:
            start_dt = st.date_input("Start Date", value=date.today(), key="sched_start_dt")
        with c2:
            horizon = st.slider(
                "Planning Horizon (days)",
                min_value=1,
                max_value=60,
                value=14,
                step=1,
                key="sched_horizon",
            )
        with c3:
            st.markdown(
                uh._html_block(
                    [
                        '<div style="padding-top:1.3rem;">',
                        '<div style="background:#EEF2FF;border:1px solid #C7D2FE;border-radius:10px;'
                        'padding:0.45rem 0.7rem;text-align:center;">',
                        '<div style="font-size:0.66rem;font-weight:700;color:#4338CA;'
                        'text-transform:uppercase;letter-spacing:0.06em;">Session Block</div>',
                        f'<div style="font-size:0.98rem;font-weight:800;color:#312E81;">'
                        f'{uh._esc(uh.format_hours(session_hours))}</div>',
                        '</div></div>',
                    ]
                ),
                unsafe_allow_html=True,
            )

        gen_btn = st.form_submit_button("Generate Schedule", type="primary")

    if gen_btn:
        try:
            with sm.open_app_db() as conn:
                result = scheduler_service.generate_schedule(
                    conn,
                    token,
                    start_date=start_dt,
                    horizon_days=int(horizon),
                )
            sm.set_flash(
                st.session_state,
                "success",
                f"Schedule generated: {uh.format_hours(result['total_allocated_hours'])} allocated "
                f"across {len(result['allocations'])} session(s); "
                f"{len(result['unschedulable'])} task(s) reported as unschedulable.",
            )
            st.rerun()
        except AuthenticationError as exc:
            sm.expire_and_redirect(str(exc))
            return
        except (ValidationError, AuthorizationError) as exc:
            uh.show_error(exc)
        except Exception as exc:
            uh.show_error(exc)

    st.divider()

    allocations = latest_sched["allocations"]
    unschedulable = latest_sched["unschedulable"]
    generated_at = latest_sched.get("generated_at")

    if not generated_at and not allocations and not unschedulable:
        uh.render_empty_card(
            "No schedule generated yet",
            "Pick a start date and planning horizon above, then click 'Generate Schedule'.",
            icon="＋",
        )
        return

    uh.render_kpi_row(
        [
            ("Allocated Hours", uh.format_hours(latest_sched["total_allocated_hours"]), "Scheduled study", "indigo"),
            ("Study Sessions", len(allocations), f"~{uh.format_hours(session_hours)} max block", "emerald"),
            (
                "Unscheduled Hours",
                uh.format_hours(latest_sched["total_unscheduled_hours"]),
                "Shortfall" if float(latest_sched["total_unscheduled_hours"]) > 0 else "None",
                "amber" if float(latest_sched["total_unscheduled_hours"]) > 0 else "slate",
            ),
            (
                "Unschedulable Tasks",
                len(unschedulable),
                "Action needed" if unschedulable else "All fit",
                "rose" if unschedulable else "emerald",
            ),
        ]
    )
    if generated_at:
        st.caption(
            f"Last generated: `{generated_at}` (UTC) — earliest deadline, then highest U/I/E priority."
        )

    uh.render_section_header(
        "Daily Capacity Check",
        "Verifies that total scheduled blocks never exceed your configured weekday capacity.",
    )
    if allocations:
        daily_rows = _summarize_daily_allocations(allocations, avail_map)
        _render_daily_capacity_bars(daily_rows)

        st.divider()
        uh.render_section_header(
            f"Recommended Study Sessions ({len(allocations)})",
            "Switch between a day-by-day timeline or the full session table.",
        )
        view_mode = st.radio(
            "Session View",
            ["Day Timeline", "Table View"],
            horizontal=True,
            label_visibility="collapsed",
            key="sched_view_mode",
        )
        if view_mode == "Day Timeline":
            _render_schedule_timeline(allocations, avail_map)
        else:
            block_rows = [
                {
                    "Date": b["study_date"],
                    "Session": b["session_index"],
                    "Course": b["course_code"],
                    "Task": b["task_title"],
                    "Deadline": b["task_deadline"],
                    "Priority": b["priority_score"],
                    "Allocated (h)": b["allocated_hours"],
                }
                for b in allocations
            ]
            st.dataframe(block_rows, use_container_width=True, hide_index=True)
    else:
        uh.render_empty_card(
            "No sessions allocated",
            "No active study blocks could be placed for the latest scheduling run.",
            icon="◇",
        )

    st.divider()
    uh.render_section_header(
        "Unschedulable Tasks Report",
        "Explicitly lists any task that could not be fully allocated before its deadline.",
    )
    if not unschedulable:
        uh.render_alert_card(
            "All Active Tasks Scheduled",
            "Every eligible task fit within your planning horizon and daily capacity.",
            severity="info",
        )
    else:
        _render_unschedulable_cards(unschedulable)


def _render_availability_tab(
    token: str | None, avail_map: dict[int, float], session_hours: float
) -> None:
    total_cap = round(sum(avail_map.values()), 2)
    active_days = sum(1 for h in avail_map.values() if float(h) > 0)

    uh.render_kpi_row(
        [
            ("Weekly Capacity", uh.format_hours(total_cap), "Total study budget", "indigo"),
            ("Daily Average", uh.format_hours(total_cap / 7.0), "Across 7 days", "emerald"),
            ("Active Study Days", f"{active_days}/7", "With > 0h set", "amber"),
            ("Preferred Session", uh.format_hours(session_hours), "Target block size", "slate"),
        ]
    )

    uh.render_section_header(
        "Current Weekly Capacity Profile",
        "Visual snapshot of study hours currently allocated to each weekday.",
    )
    scale_max = max(8.0, max((float(v) for v in avail_map.values()), default=0.0))
    preview_rows = []
    for idx in range(7):
        hrs = float(avail_map.get(idx, 0.0))
        pct = min((hrs / scale_max) * 100.0, 100.0) if scale_max > 0 else 0.0
        accent = "indigo" if hrs >= 2.0 else ("amber" if hrs > 0 else "slate")
        badge = "Active" if hrs > 0 else "Rest"
        preview_rows.append(
            {
                "label": DAY_NAMES[idx],
                "right_text": f"{hrs:.2f}h / day",
                "pct": pct,
                "accent": accent,
                "badge_text": badge,
            }
        )
    uh.render_meter_bars(preview_rows)

    st.divider()
    uh.render_section_header(
        "Edit Weekly Availability & Session Length",
        "Configure realistic hours per day (0.0 – 24.0) and your preferred uninterrupted study block.",
    )
    with st.form("availability_form"):
        new_hours: dict[int, float] = {}

        row1 = st.columns(4)
        for idx in range(4):
            with row1[idx]:
                new_hours[idx] = float(
                    st.number_input(
                        DAY_NAMES[idx],
                        min_value=0.0,
                        max_value=24.0,
                        value=float(avail_map.get(idx, 0.0)),
                        step=0.5,
                        key=f"avail_day_{idx}",
                    )
                )

        row2 = st.columns(4)
        for col_i, idx in enumerate(range(4, 7)):
            with row2[col_i]:
                new_hours[idx] = float(
                    st.number_input(
                        DAY_NAMES[idx],
                        min_value=0.0,
                        max_value=24.0,
                        value=float(avail_map.get(idx, 0.0)),
                        step=0.5,
                        key=f"avail_day_{idx}",
                    )
                )
        with row2[3]:
            st.write("")

        new_session = st.slider(
            "Preferred Study Session Length (hours)",
            min_value=0.5,
            max_value=3.0,
            value=max(0.5, min(3.0, float(session_hours))),
            step=0.5,
            key="avail_pref_session",
        )
        save_btn = st.form_submit_button("Save Preferences", type="primary")

    if save_btn:
        try:
            with sm.open_app_db() as conn:
                workload_service.set_availability(conn, token, new_hours)
                saved_session = workload_service.update_preferred_session_hours(
                    conn, token, float(new_session)
                )
            st.session_state["preferred_session_hours"] = saved_session
            sm.set_flash(
                st.session_state,
                "success",
                "Availability and preferred study-session length saved.",
            )
            st.rerun()
        except AuthenticationError as exc:
            sm.expire_and_redirect(str(exc))
            return
        except (ValidationError, AuthorizationError) as exc:
            uh.show_error(exc)
        except Exception as exc:
            uh.show_error(exc)

    st.caption(
        "Tip: Re-run 'Generate Schedule' in the first tab after updating your daily capacity or session length."
    )


def _render_workload_conflicts_tab(token: str | None) -> None:
    uh.render_section_header(
        "7-Day Workload Analysis",
        "Compare due task effort or scheduled study blocks against your available daily hours.",
    )
    c1, c2, c3 = st.columns([1.4, 1.8, 1.4])
    with c1:
        week_start = st.date_input("Week Start", value=date.today(), key="wl_week_start")
    with c2:
        mode = st.selectbox(
            "Load Basis",
            ["due", "scheduled"],
            format_func=lambda m: "Due Task Effort" if m == "due" else "Generated Schedule Hours",
            key="wl_mode",
        )
    with c3:
        conflict_horizon = st.selectbox(
            "Conflict Scan Window",
            [7, 14, 30],
            index=1,
            format_func=lambda d: f"Next {d} days",
            key="cf_horizon",
        )

    try:
        with sm.open_app_db() as conn:
            week_load = workload_service.analyze_week(
                conn, token, week_start=week_start, mode=mode
            )
            conflicts = conflict_service.detect_conflicts(
                conn, token, horizon_days=int(conflict_horizon)
            )
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return
    except (ValidationError, AuthorizationError) as exc:
        uh.show_error(exc)
        return
    except Exception as exc:
        uh.show_error(exc)
        return

    if week_load["is_week_overloaded"]:
        uh.render_alert_card(
            f"Overload Detected — {len(week_load['overloaded_days'])} overloaded day(s)",
            f"{uh.format_hours(week_load['total_planned_hours'])} planned vs. "
            f"{uh.format_hours(week_load['total_available_hours'])} available.",
            severity="high",
        )
    else:
        uh.render_alert_card(
            "All Days Fit Capacity",
            f"{uh.format_hours(week_load['total_planned_hours'])} planned vs. "
            f"{uh.format_hours(week_load['total_available_hours'])} available.",
            severity="info",
        )

    wl_meters: list[dict] = []
    for d in week_load["days"]:
        planned = float(d["due_hours"]) if mode == "due" else float(d["scheduled_hours"])
        cap = float(d["available_hours"])
        short_day = str(d["day_name"])[:3]
        if cap <= 0 and planned > 0:
            pct, accent, badge = 100.0, "rose", "No Cap"
        elif cap <= 0:
            pct, accent, badge = 0.0, "slate", "Rest"
        else:
            ratio = (planned / cap) * 100.0
            pct = min(ratio, 100.0)
            if d["is_overloaded"]:
                accent, badge = "rose", f"+{float(d['excess_hours']):.1f}h"
            elif ratio >= 85.0:
                accent, badge = "amber", "Tight"
            elif planned > 0:
                accent, badge = "emerald", "OK"
            else:
                accent, badge = "slate", "Open"

        wl_meters.append(
            {
                "label": f"{short_day} · {d['date']}",
                "right_text": f"{planned:.2f}h / {cap:.2f}h",
                "pct": pct,
                "accent": accent,
                "badge_text": badge,
            }
        )
    uh.render_meter_bars(wl_meters)

    with st.expander("View detailed 7-day workload table", expanded=False):
        wl_rows = [
            {
                "Date": d["date"],
                "Day": d["day_name"],
                "Due (h)": d["due_hours"],
                "Scheduled (h)": d["scheduled_hours"],
                "Available (h)": d["available_hours"],
                "Excess (h)": d["excess_hours"],
                "Status": "Overloaded" if d["is_overloaded"] else "OK",
            }
            for d in week_load["days"]
        ]
        st.dataframe(wl_rows, use_container_width=True, hide_index=True)

    st.divider()
    uh.render_section_header(
        f"Conflict Detection Radar ({conflicts['total_conflicts']} total)",
        f"Scanning overloaded days, 48h clusters, prep shortfalls, and late prerequisites over the next {conflict_horizon} days.",
    )

    categories = (
        ("Overloaded Days", "overloaded_days", "high"),
        ("Deadline Clusters (48h)", "deadline_clusters", "medium"),
        ("Insufficient Prep Time", "insufficient_prep_time", "high"),
        ("Dependency Conflicts", "dependency_conflicts", "high"),
    )

    grid_parts = ['<div class="sb-kpi-grid" style="margin-bottom:0.8rem;">']
    for title, key, sev in categories:
        cnt = len(conflicts[key])
        accent = "emerald" if cnt == 0 else ("rose" if sev == "high" else "amber")
        fg, bg = uh.ACCENT_HEX[accent]
        grid_parts.extend(
            [
                '<div class="sb-kpi-card" style="padding:0.82rem 0.96rem;">',
                f'<div class="sb-kpi-top" style="background:{fg};"></div>',
                f'<div class="sb-kpi-label">{uh._esc(title)}</div>',
                f'<div class="sb-kpi-val" style="font-size:1.45rem;">{cnt}</div>',
                f'<span class="sb-kpi-delta" style="color:{fg};background:{bg};">'
                f'{"Clear" if cnt == 0 else "Alert"}</span>',
                '</div>',
            ]
        )
    grid_parts.append('</div>')
    st.markdown(uh._html_block(grid_parts), unsafe_allow_html=True)

    if conflicts["total_conflicts"] == 0:
        uh.render_alert_card(
            "Zero Conflicts Detected",
            f"No deadline, capacity, or dependency issues found over the next {conflict_horizon} days.",
            severity="info",
        )
        return

    for title, key, sev in categories:
        items = conflicts[key]
        with st.expander(f"{title} ({len(items)})", expanded=bool(items)):
            if not items:
                st.caption("None detected.")
            else:
                for item in items:
                    uh.render_alert_card(title, item["message"], severity=sev)


def render() -> None:
    """Render SaaS Availability, Workload Analysis, Conflicts, and Study Schedule workspace."""
    token = sm.get_token(st.session_state)
    session_hours = float(st.session_state.get("preferred_session_hours") or 1.5)

    try:
        with sm.open_app_db() as conn:
            avail_map = workload_service.get_availability(conn, token)
            latest_sched = scheduler_service.get_latest_schedule(conn, token)
    except AuthenticationError as exc:
        sm.expire_and_redirect(str(exc))
        return
    except (AuthorizationError, Exception) as exc:
        uh.show_error(exc)
        return

    weekly_cap = round(sum(avail_map.values()), 2)
    badge = f"Weekly Cap: {weekly_cap:.1f}h" if weekly_cap > 0 else "Set Availability First"
    uh.render_page_header(
        "Availability & Schedule",
        "Set daily study hours, analyze workload capacity, review conflicts, and generate your heuristic study plan.",
        eyebrow="Planning Engine",
        badge=badge,
    )

    tab_sched, tab_avail, tab_wl = st.tabs(
        ["Study Schedule", "Availability & Preferences", "Workload & Conflicts"]
    )
    with tab_sched:
        _render_schedule_tab(token, avail_map, latest_sched, session_hours)
    with tab_avail:
        _render_availability_tab(token, avail_map, session_hours)
    with tab_wl:
        _render_workload_conflicts_tab(token)
