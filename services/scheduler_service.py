"""Heuristic study schedule generator with capacity & prerequisite enforcement (FR-05)."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import (
    availability_repo,
    dependency_repo,
    schedule_repo,
    task_repo,
)
from services import priority_service
from utils.exceptions import ValidationError
from utils.time_helpers import (
    format_iso_date,
    parse_iso_date,
    today_local_date,
    utc_now_iso,
)

EPSILON = 1e-6


def _validate_horizon_days(horizon_days: int) -> int:
    if isinstance(horizon_days, bool) or not isinstance(horizon_days, int):
        raise ValidationError("Planning horizon must be a positive integer number of days.")
    if not (1 <= horizon_days <= 90):
        raise ValidationError("Planning horizon must be between 1 and 90 days.")
    return horizon_days


def build_heuristic_schedule(
    tasks: list[dict[str, Any]],
    availability_map: dict[int, float],
    dependency_edges: list[tuple[int, int]],
    *,
    preferred_session_hours: float = 1.5,
    start_date: date | None = None,
    horizon_days: int = 14,
) -> dict[str, Any]:
    """Pure greedy heuristic scheduler respecting capacity, effort, deadlines, and deps.

    Ordering rule:
        Among incomplete eligible tasks (deadline >= day and all prerequisites
        Completed or fully allocated earlier), select earliest deadline first,
        breaking ties by highest U/I/E priority score, then lowest task ID.
    """
    start = start_date or today_local_date()
    days_count = _validate_horizon_days(horizon_days)
    end_date = start + timedelta(days=days_count - 1)
    session_cap = max(0.5, min(3.0, float(preferred_session_hours)))

    task_by_id: dict[int, dict[str, Any]] = {}
    remaining_map: dict[int, float] = {}
    due_map: dict[int, date] = {}
    score_map: dict[int, float] = {}
    completed_ids: set[int] = set()

    for raw in tasks:
        tid = int(raw["id"])
        task_by_id[tid] = dict(raw)
        due = parse_iso_date(raw["deadline"])
        due_map[tid] = due
        status = str(raw.get("status", "Pending"))
        rem = round(float(raw.get("remaining_effort", raw.get("estimated_effort", 0.0))), 2)
        if status == "Completed" or rem <= EPSILON:
            completed_ids.add(tid)
            remaining_map[tid] = 0.0
            score_map[tid] = float(raw.get("priority_score", 0.0))
        else:
            remaining_map[tid] = rem
            score_map[tid] = priority_service.calculate_priority(
                due,
                int(raw["importance"]),
                float(raw["estimated_effort"]),
                reference_date=start,
            )

    prereqs_map: dict[int, list[int]] = {}
    for task_id, prereq_id in dependency_edges:
        t_id, p_id = int(task_id), int(prereq_id)
        if t_id in task_by_id and p_id in task_by_id:
            prereqs_map.setdefault(t_id, []).append(p_id)

    ready_done_ids: set[int] = set(completed_ids)
    overdue_ids: set[int] = {
        tid for tid, rem in remaining_map.items()
        if rem > EPSILON and due_map[tid] < start
    }

    allocations: list[dict[str, Any]] = []
    allocated_by_task: dict[int, float] = {}

    for offset in range(days_count):
        day = start + timedelta(days=offset)
        day_iso = format_iso_date(day)
        day_capacity = round(max(0.0, float(availability_map.get(day.weekday(), 0.0))), 2)
        session_idx = 1

        while day_capacity > EPSILON:
            eligible: list[int] = []
            for tid, rem in remaining_map.items():
                if rem <= EPSILON or tid in overdue_ids:
                    continue
                if due_map[tid] < day:
                    continue
                prereqs = prereqs_map.get(tid, [])
                if all(p in ready_done_ids for p in prereqs):
                    eligible.append(tid)

            if not eligible:
                break

            eligible.sort(key=lambda tid: (due_map[tid], -score_map[tid], tid))
            chosen = eligible[0]

            block = round(min(session_cap, remaining_map[chosen], day_capacity), 2)
            if block <= EPSILON:
                break

            allocations.append(
                {
                    "task_id": chosen,
                    "study_date": day_iso,
                    "session_index": session_idx,
                    "allocated_hours": block,
                }
            )
            session_idx += 1

            remaining_map[chosen] = round(max(0.0, remaining_map[chosen] - block), 2)
            day_capacity = round(max(0.0, day_capacity - block), 2)
            allocated_by_task[chosen] = round(allocated_by_task.get(chosen, 0.0) + block, 2)

            if remaining_map[chosen] <= EPSILON:
                remaining_map[chosen] = 0.0
                ready_done_ids.add(chosen)

    unschedulable: list[dict[str, Any]] = []
    for tid in sorted(remaining_map, key=lambda t: (due_map[t], -score_map[t], t)):
        rem = round(remaining_map[tid], 2)
        if rem <= EPSILON:
            continue

        due = due_map[tid]
        incomplete_prereqs = [p for p in prereqs_map.get(tid, []) if p not in ready_done_ids]

        if tid in overdue_ids:
            reason = f"Task is overdue (deadline {format_iso_date(due)} is before {format_iso_date(start)})."
        elif incomplete_prereqs:
            prereq_titles = ", ".join(str(task_by_id[p]["title"]) for p in incomplete_prereqs)
            reason = f"Blocked by incomplete/unschedulable prerequisite(s): {prereq_titles}."
        elif due > end_date:
            reason = (
                f"Deadline ({format_iso_date(due)}) exceeds planning horizon "
                f"({format_iso_date(end_date)}); insufficient capacity within current window."
            )
        else:
            reason = (
                f"Insufficient daily study capacity before deadline "
                f"({format_iso_date(due)})."
            )

        unschedulable.append(
            {
                "task_id": tid,
                "remaining_unscheduled_hours": rem,
                "reason": reason,
            }
        )

    total_allocated = round(sum(a["allocated_hours"] for a in allocations), 2)
    total_unscheduled = round(sum(u["remaining_unscheduled_hours"] for u in unschedulable), 2)

    return {
        "start_date": format_iso_date(start),
        "end_date": format_iso_date(end_date),
        "horizon_days": days_count,
        "preferred_session_hours": session_cap,
        "allocations": allocations,
        "unschedulable": unschedulable,
        "total_allocated_hours": total_allocated,
        "total_unscheduled_hours": total_unscheduled,
    }


def generate_schedule(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    start_date: str | date | None = None,
    horizon_days: int = 14,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Generate and atomically persist a study schedule for the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    start = parse_iso_date(start_date) if start_date is not None else today_local_date()
    days_count = _validate_horizon_days(horizon_days)

    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)
    avail_map = availability_repo.get_availability_map(conn, user_id=ctx.user_id)
    dep_edges = dependency_repo.get_all_edges(conn, user_id=ctx.user_id)

    plan = build_heuristic_schedule(
        tasks,
        avail_map,
        dep_edges,
        preferred_session_hours=ctx.preferred_session_hours,
        start_date=start,
        horizon_days=days_count,
    )

    generated_at = utc_now_iso()
    schedule_repo.replace_schedule(
        conn,
        user_id=ctx.user_id,
        allocations=plan["allocations"],
        unschedulable=plan["unschedulable"],
        generated_at=generated_at,
    )

    stored_allocations = schedule_repo.get_allocations(conn, user_id=ctx.user_id)
    stored_unschedulable = schedule_repo.get_unschedulable(conn, user_id=ctx.user_id)

    return {
        "generated_at": generated_at,
        "start_date": plan["start_date"],
        "end_date": plan["end_date"],
        "horizon_days": plan["horizon_days"],
        "preferred_session_hours": plan["preferred_session_hours"],
        "allocations": stored_allocations,
        "unschedulable": stored_unschedulable,
        "total_allocated_hours": plan["total_allocated_hours"],
        "total_unscheduled_hours": plan["total_unscheduled_hours"],
    }


def get_latest_schedule(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Retrieve the latest persisted schedule and unschedulable report for the student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    allocations = schedule_repo.get_allocations(conn, user_id=ctx.user_id)
    unschedulable = schedule_repo.get_unschedulable(conn, user_id=ctx.user_id)

    generated_at: str | None = None
    if allocations:
        generated_at = str(allocations[0]["generated_at"])
    elif unschedulable:
        generated_at = str(unschedulable[0]["generated_at"])

    return {
        "generated_at": generated_at,
        "allocations": allocations,
        "unschedulable": unschedulable,
        "total_allocated_hours": round(
            sum(float(a["allocated_hours"]) for a in allocations), 2
        ),
        "total_unscheduled_hours": round(
            sum(float(u["remaining_unscheduled_hours"]) for u in unschedulable), 2
        ),
    }
