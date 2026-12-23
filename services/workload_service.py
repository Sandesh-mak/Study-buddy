"""Daily capacity management and workload overload analysis (FR-03)."""

from __future__ import annotations

import math
import sqlite3
from datetime import date, timedelta
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import availability_repo, schedule_repo, task_repo, user_repo
from utils.exceptions import ValidationError
from utils.time_helpers import DAY_NAMES, format_iso_date, parse_iso_date, today_local_date

EPSILON = 1e-9
VALID_MODES = ("due", "scheduled")


def validate_available_hours(hours: float) -> float:
    """Validate daily study availability in [0, 24] hours."""
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValidationError("Available study hours must be a number.")
    value = float(hours)
    if not math.isfinite(value) or value < 0 or value > 24:
        raise ValidationError("Available study hours must be between 0 and 24.")
    return round(value, 2)


def validate_session_hours(hours: float) -> float:
    """Validate preferred study-session length in [0.5, 3.0] hours."""
    if isinstance(hours, bool) or not isinstance(hours, (int, float)):
        raise ValidationError("Preferred session length must be a number.")
    value = float(hours)
    if not math.isfinite(value) or value < 0.5 or value > 3.0:
        raise ValidationError(
            "Preferred study-session length must be between 0.5 and 3.0 hours."
        )
    return round(value, 2)


def compute_day_load(
    target_date: str | date,
    tasks: list[dict[str, Any]],
    available_hours: float,
    *,
    scheduled_hours: float = 0.0,
    mode: str = "due",
) -> dict[str, Any]:
    """Pure calculation comparing one day's planned work against daily capacity."""
    if mode not in VALID_MODES:
        raise ValidationError(f"Invalid workload mode '{mode}'. Use 'due' or 'scheduled'.")

    day = parse_iso_date(target_date)
    day_iso = format_iso_date(day)
    capacity = validate_available_hours(available_hours)

    due_tasks: list[dict[str, Any]] = []
    due_hours = 0.0
    for task in tasks:
        if task.get("status") == "Completed":
            continue
        if format_iso_date(parse_iso_date(task["deadline"])) == day_iso:
            rem = float(task.get("remaining_effort", task.get("estimated_effort", 0.0)))
            if rem > 0:
                due_hours += rem
                due_tasks.append(task)

    due_hours = round(due_hours, 2)
    sched_hours = round(max(0.0, float(scheduled_hours)), 2)
    planned_hours = due_hours if mode == "due" else sched_hours
    excess_hours = round(max(0.0, planned_hours - capacity), 2)
    utilization_pct = (
        round((planned_hours / capacity) * 100.0, 1)
        if capacity > 0
        else (None if planned_hours > 0 else 0.0)
    )
    is_overloaded = planned_hours > capacity + EPSILON

    return {
        "date": day_iso,
        "day_of_week": day.weekday(),
        "day_name": DAY_NAMES[day.weekday()],
        "available_hours": capacity,
        "due_hours": due_hours,
        "scheduled_hours": sched_hours,
        "planned_hours": planned_hours,
        "excess_hours": excess_hours,
        "utilization_pct": utilization_pct,
        "is_overloaded": is_overloaded,
        "due_task_count": len(due_tasks),
        "mode": mode,
    }


def compute_week_load(
    week_start: str | date,
    tasks: list[dict[str, Any]],
    availability_map: dict[int, float],
    *,
    scheduled_by_date: dict[str, float] | None = None,
    mode: str = "due",
) -> dict[str, Any]:
    """Pure 7-day workload aggregation and overload summary."""
    start = parse_iso_date(week_start)
    sched_map = scheduled_by_date or {}
    days: list[dict[str, Any]] = []

    for offset in range(7):
        current = start + timedelta(days=offset)
        current_iso = format_iso_date(current)
        capacity = float(availability_map.get(current.weekday(), 0.0))
        day_result = compute_day_load(
            current,
            tasks,
            capacity,
            scheduled_hours=float(sched_map.get(current_iso, 0.0)),
            mode=mode,
        )
        days.append(day_result)

    total_planned = round(sum(d["planned_hours"] for d in days), 2)
    total_available = round(sum(d["available_hours"] for d in days), 2)
    overloaded_days = [d["date"] for d in days if d["is_overloaded"]]
    week_excess = round(max(0.0, total_planned - total_available), 2)
    is_week_overloaded = (total_planned > total_available + EPSILON) or bool(overloaded_days)

    return {
        "week_start": format_iso_date(start),
        "week_end": format_iso_date(start + timedelta(days=6)),
        "mode": mode,
        "total_planned_hours": total_planned,
        "total_available_hours": total_available,
        "excess_hours": week_excess,
        "is_week_overloaded": is_week_overloaded,
        "overloaded_days": overloaded_days,
        "days": days,
    }


def set_availability(
    conn: sqlite3.Connection,
    token: str | None,
    hours_by_day: dict[int, float],
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[int, float]:
    """Save weekday study capacities (0=Monday..6=Sunday) for the student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    if not isinstance(hours_by_day, dict) or not hours_by_day:
        raise ValidationError("Provide at least one weekday availability entry.")

    cleaned: dict[int, float] = {}
    for day_idx, raw_hours in hours_by_day.items():
        if isinstance(day_idx, bool) or not isinstance(day_idx, int) or not (0 <= day_idx <= 6):
            raise ValidationError("day_of_week must be an integer between 0 (Mon) and 6 (Sun).")
        cleaned[day_idx] = validate_available_hours(raw_hours)

    availability_repo.set_weekly_availability(conn, user_id=ctx.user_id, hours_by_day=cleaned)
    return availability_repo.get_availability_map(conn, user_id=ctx.user_id)


def get_availability(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[int, float]:
    """Return full 0..6 weekday capacity map for the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    return availability_repo.get_availability_map(conn, user_id=ctx.user_id)


def update_preferred_session_hours(
    conn: sqlite3.Connection,
    token: str | None,
    hours: float,
    *,
    jwt_handler: JWTHandler | None = None,
) -> float:
    """Update the authenticated student's preferred study-session length (0.5-3.0h)."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    clean_hours = validate_session_hours(hours)
    user_repo.update_preferred_session_hours(conn, ctx.user_id, clean_hours)
    return clean_hours


def _scheduled_hours_map(
    conn: sqlite3.Connection, user_id: int, start_date: str, end_date: str
) -> dict[str, float]:
    rows = schedule_repo.get_allocations(
        conn, user_id=user_id, start_date=start_date, end_date=end_date
    )
    totals: dict[str, float] = {}
    for row in rows:
        key = str(row["study_date"])
        totals[key] = round(totals.get(key, 0.0) + float(row["allocated_hours"]), 2)
    return totals


def analyze_day(
    conn: sqlite3.Connection,
    token: str | None,
    target_date: str | date | None = None,
    *,
    mode: str = "due",
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Analyze workload vs. available study capacity for a single date."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    day = parse_iso_date(target_date) if target_date is not None else today_local_date()
    day_iso = format_iso_date(day)

    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)
    avail_map = availability_repo.get_availability_map(conn, user_id=ctx.user_id)
    sched_map = _scheduled_hours_map(conn, ctx.user_id, day_iso, day_iso)

    return compute_day_load(
        day,
        tasks,
        avail_map.get(day.weekday(), 0.0),
        scheduled_hours=sched_map.get(day_iso, 0.0),
        mode=mode,
    )


def analyze_week(
    conn: sqlite3.Connection,
    token: str | None,
    week_start: str | date | None = None,
    *,
    mode: str = "due",
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Analyze workload vs. available study capacity across a 7-day window."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    start = parse_iso_date(week_start) if week_start is not None else today_local_date()
    start_iso = format_iso_date(start)
    end_iso = format_iso_date(start + timedelta(days=6))

    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)
    avail_map = availability_repo.get_availability_map(conn, user_id=ctx.user_id)
    sched_map = _scheduled_hours_map(conn, ctx.user_id, start_iso, end_iso)

    return compute_week_load(
        start,
        tasks,
        avail_map,
        scheduled_by_date=sched_map,
        mode=mode,
    )
