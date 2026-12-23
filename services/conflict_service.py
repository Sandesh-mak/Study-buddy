"""Deadline, capacity, clustering, and dependency conflict detection (FR-04)."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import availability_repo, dependency_repo, task_repo
from services.workload_service import EPSILON
from utils.exceptions import ValidationError
from utils.time_helpers import format_iso_date, parse_iso_date, today_local_date

CLUSTER_MIN_TASKS = 3
CLUSTER_WINDOW_DAYS = 2  # 48-hour inclusive window


def _capacity_until_deadline(
    ref_date: date, deadline: date, availability_map: dict[int, float]
) -> float:
    if deadline < ref_date:
        return 0.0
    total = 0.0
    current = ref_date
    while current <= deadline:
        total += float(availability_map.get(current.weekday(), 0.0))
        current += timedelta(days=1)
    return round(total, 2)


def detect_conflicts_from_data(
    tasks: list[dict[str, Any]],
    availability_map: dict[int, float],
    dependencies: list[dict[str, Any]],
    *,
    reference_date: date | None = None,
    horizon_days: int = 14,
) -> dict[str, Any]:
    """Pure conflict detection across all four SRS FR-04 conflict categories."""
    if isinstance(horizon_days, bool) or not isinstance(horizon_days, int) or horizon_days <= 0:
        raise ValidationError("horizon_days must be a positive integer.")

    ref = reference_date or today_local_date()
    incomplete = [
        t for t in tasks
        if t.get("status") != "Completed" and float(t.get("remaining_effort", 0.0)) > 0
    ]

    # 1. Overloaded Days (FR-04.1)
    overloaded_days: list[dict[str, Any]] = []
    due_by_date: dict[date, list[dict[str, Any]]] = {}
    for task in incomplete:
        due = parse_iso_date(task["deadline"])
        due_by_date.setdefault(due, []).append(task)

    for offset in range(horizon_days):
        day = ref + timedelta(days=offset)
        day_tasks = due_by_date.get(day, [])
        if not day_tasks:
            continue
        planned = round(sum(float(t["remaining_effort"]) for t in day_tasks), 2)
        capacity = round(float(availability_map.get(day.weekday(), 0.0)), 2)
        if planned > capacity + EPSILON:
            overloaded_days.append(
                {
                    "type": "overloaded_day",
                    "severity": "high",
                    "date": format_iso_date(day),
                    "planned_hours": planned,
                    "available_hours": capacity,
                    "excess_hours": round(planned - capacity, 2),
                    "task_ids": [int(t["id"]) for t in day_tasks],
                    "message": (
                        f"{format_iso_date(day)} has {planned:.2f}h due "
                        f"against {capacity:.2f}h available."
                    ),
                }
            )

    # 2. Deadline Clustering (FR-04.2): >= 3 incomplete tasks within 48 hours
    deadline_clusters: list[dict[str, Any]] = []
    sorted_incomplete = sorted(
        incomplete, key=lambda t: (parse_iso_date(t["deadline"]), int(t["id"]))
    )
    seen_task_sets: list[set[int]] = []
    for i, first in enumerate(sorted_incomplete):
        start_due = parse_iso_date(first["deadline"])
        window_tasks = [first]
        for nxt in sorted_incomplete[i + 1 :]:
            if (parse_iso_date(nxt["deadline"]) - start_due).days <= CLUSTER_WINDOW_DAYS:
                window_tasks.append(nxt)
            else:
                break
        if len(window_tasks) >= CLUSTER_MIN_TASKS:
            current_ids = {int(t["id"]) for t in window_tasks}
            if any(current_ids.issubset(prev) for prev in seen_task_sets):
                continue
            seen_task_sets.append(current_ids)
            end_due = parse_iso_date(window_tasks[-1]["deadline"])
            deadline_clusters.append(
                {
                    "type": "deadline_cluster",
                    "severity": "medium",
                    "start_date": format_iso_date(start_due),
                    "end_date": format_iso_date(end_due),
                    "task_count": len(window_tasks),
                    "task_ids": [int(t["id"]) for t in window_tasks],
                    "task_titles": [str(t["title"]) for t in window_tasks],
                    "message": (
                        f"{len(window_tasks)} tasks are due within 48h "
                        f"({format_iso_date(start_due)} to {format_iso_date(end_due)})."
                    ),
                }
            )

    # 3. Insufficient Preparation Time (FR-04.3)
    insufficient_prep_time: list[dict[str, Any]] = []
    for task in sorted_incomplete:
        due = parse_iso_date(task["deadline"])
        rem = round(float(task["remaining_effort"]), 2)
        cap_available = _capacity_until_deadline(ref, due, availability_map)
        if rem > cap_available + EPSILON:
            reason = (
                "Task is overdue with remaining effort."
                if due < ref
                else (
                    f"Needs {rem:.2f}h before {format_iso_date(due)}, "
                    f"but only {cap_available:.2f}h available."
                )
            )
            insufficient_prep_time.append(
                {
                    "type": "insufficient_prep_time",
                    "severity": "high",
                    "task_id": int(task["id"]),
                    "task_title": str(task["title"]),
                    "deadline": format_iso_date(due),
                    "remaining_effort": rem,
                    "available_capacity": cap_available,
                    "shortfall_hours": round(rem - cap_available, 2),
                    "message": reason,
                }
            )

    # 4. Dependency Deadline Conflicts (FR-04.4)
    dependency_conflicts: list[dict[str, Any]] = []
    for dep in dependencies:
        if dep.get("prerequisite_status") == "Completed":
            continue
        if dep.get("task_status") == "Completed":
            continue
        task_due = parse_iso_date(dep["task_deadline"])
        prereq_due = parse_iso_date(dep["prerequisite_deadline"])
        if prereq_due > task_due:
            dependency_conflicts.append(
                {
                    "type": "dependency_deadline_conflict",
                    "severity": "high",
                    "task_id": int(dep["task_id"]),
                    "task_title": str(dep["task_title"]),
                    "task_deadline": format_iso_date(task_due),
                    "prerequisite_task_id": int(dep["prerequisite_task_id"]),
                    "prerequisite_title": str(dep["prerequisite_title"]),
                    "prerequisite_deadline": format_iso_date(prereq_due),
                    "message": (
                        f"Prerequisite '{dep['prerequisite_title']}' "
                        f"(due {format_iso_date(prereq_due)}) is due after "
                        f"'{dep['task_title']}' (due {format_iso_date(task_due)})."
                    ),
                }
            )

    total_conflicts = (
        len(overloaded_days)
        + len(deadline_clusters)
        + len(insufficient_prep_time)
        + len(dependency_conflicts)
    )
    return {
        "reference_date": format_iso_date(ref),
        "horizon_days": horizon_days,
        "total_conflicts": total_conflicts,
        "overloaded_days": overloaded_days,
        "deadline_clusters": deadline_clusters,
        "insufficient_prep_time": insufficient_prep_time,
        "dependency_conflicts": dependency_conflicts,
    }


def detect_conflicts(
    conn: sqlite3.Connection,
    token: str | None,
    reference_date: date | None = None,
    *,
    horizon_days: int = 14,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Scan the authenticated student's tasks, capacities, and dependencies for conflicts."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    tasks = task_repo.list_tasks(conn, user_id=ctx.user_id)
    avail_map = availability_repo.get_availability_map(conn, user_id=ctx.user_id)
    deps = dependency_repo.get_detailed_dependencies(conn, user_id=ctx.user_id)
    return detect_conflicts_from_data(
        tasks,
        avail_map,
        deps,
        reference_date=reference_date,
        horizon_days=horizon_days,
    )
