"""Dynamic data-derived academic progress analytics (FR-07)."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import course_repo, task_repo
from utils.time_helpers import parse_iso_date, today_local_date


def compute_metrics(
    tasks: list[dict[str, Any]], *, reference_date: date | None = None
) -> dict[str, Any]:
    """Calculate summary progress indicators strictly from task records."""
    ref = reference_date or today_local_date()
    total = len(tasks)
    completed = 0
    pending = 0
    in_progress = 0
    overdue = 0
    remaining_hours = 0.0
    total_estimated_hours = 0.0

    for task in tasks:
        status = str(task.get("status", "Pending"))
        est = float(task.get("estimated_effort", 0.0))
        rem = float(task.get("remaining_effort", est))
        total_estimated_hours += est

        if status == "Completed":
            completed += 1
        else:
            if status == "In Progress":
                in_progress += 1
            else:
                pending += 1
            remaining_hours += max(0.0, rem)
            if parse_iso_date(task["deadline"]) < ref:
                overdue += 1

    incomplete = pending + in_progress
    completion_pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0

    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "pending_tasks": pending,
        "in_progress_tasks": in_progress,
        "incomplete_tasks": incomplete,
        "overdue_tasks": overdue,
        "remaining_workload_hours": round(remaining_hours, 2),
        "total_estimated_hours": round(total_estimated_hours, 2),
        "completed_workload_hours": round(max(0.0, total_estimated_hours - remaining_hours), 2),
        "completion_percentage": completion_pct,
    }


def get_student_metrics(
    conn: sqlite3.Connection,
    token: str | None,
    reference_date: date | None = None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Return live progress KPIs derived strictly from the student's persisted tasks."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)
    return compute_metrics(tasks, reference_date=reference_date)


def get_course_breakdown(
    conn: sqlite3.Connection,
    token: str | None,
    reference_date: date | None = None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """Return per-course progress metrics for the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    ref = reference_date or today_local_date()
    courses = course_repo.list_courses(conn, user_id=ctx.user_id)
    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)

    tasks_by_course: dict[int, list[dict[str, Any]]] = {}
    for task in tasks:
        tasks_by_course.setdefault(int(task["course_id"]), []).append(task)

    breakdown: list[dict[str, Any]] = []
    for course in courses:
        cid = int(course["id"])
        metrics = compute_metrics(tasks_by_course.get(cid, []), reference_date=ref)
        breakdown.append(
            {
                "course_id": cid,
                "course_code": str(course["course_code"]),
                "course_name": str(course["course_name"]),
                **metrics,
            }
        )
    return breakdown
