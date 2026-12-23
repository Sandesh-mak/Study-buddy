"""Authenticated, user-scoped task CRUD with priority scoring and prerequisite guards (FR-01, FR-02, FR-06)."""

from __future__ import annotations

import math
import sqlite3
from datetime import date
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import course_repo, task_repo
from services import dependency_service, priority_service
from utils.exceptions import ConflictError, NotFoundError, ValidationError
from utils.time_helpers import format_iso_date, parse_iso_date

VALID_STATUSES: tuple[str, ...] = ("Pending", "In Progress", "Completed")


def _validate_status(status: str) -> str:
    if not isinstance(status, str) or status.strip() not in VALID_STATUSES:
        raise ValidationError(
            f"Invalid status '{status}'. Expected one of: {', '.join(VALID_STATUSES)}."
        )
    return status.strip()


def _validate_title(title: str) -> str:
    if not isinstance(title, str) or not (1 <= len(title.strip()) <= 200):
        raise ValidationError("Task title must be between 1 and 200 characters.")
    return title.strip()


def _validate_remaining_effort(
    remaining_effort: float | None,
    estimated_effort: float,
    status: str,
) -> float:
    if status == "Completed":
        return 0.0
    if remaining_effort is None:
        return estimated_effort
    if isinstance(remaining_effort, bool) or not isinstance(remaining_effort, (int, float)):
        raise ValidationError("Remaining effort must be a number.")
    rem = float(remaining_effort)
    if not math.isfinite(rem) or rem < 0 or rem > estimated_effort:
        raise ValidationError(
            "Remaining effort must be between 0 and estimated effort."
        )
    return round(rem, 2)


def _assert_can_complete(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> None:
    allowed, incomplete = dependency_service.can_complete_task(
        conn, user_id=user_id, task_id=task_id
    )
    if not allowed:
        titles = ", ".join(item["title"] for item in incomplete)
        raise ConflictError(
            f"Cannot complete task while prerequisites remain incomplete: {titles}."
        )


def _assert_can_reopen(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> None:
    allowed, completed_deps = dependency_service.can_reopen_task(
        conn, user_id=user_id, task_id=task_id
    )
    if not allowed:
        titles = ", ".join(item["title"] for item in completed_deps)
        raise ConflictError(
            f"Cannot reopen task while dependent task(s) remain completed: {titles}."
        )


def create_task(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    course_id: int,
    title: str,
    deadline: str | date,
    importance: int,
    estimated_effort: float,
    status: str = "Pending",
    remaining_effort: float | None = None,
    reference_date: date | None = None,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Validate inputs, calculate U/I/E priority score, and persist a new task."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    if course_repo.get_course(conn, user_id=ctx.user_id, course_id=course_id) is None:
        raise NotFoundError("Selected course was not found.")

    clean_title = _validate_title(title)
    due = parse_iso_date(deadline)
    clean_importance = priority_service.validate_importance(importance)
    clean_effort = priority_service.validate_effort(estimated_effort)
    clean_status = _validate_status(status)
    clean_remaining = _validate_remaining_effort(
        remaining_effort, clean_effort, clean_status
    )

    score = priority_service.calculate_priority(
        due, clean_importance, clean_effort, reference_date=reference_date
    )
    return task_repo.create_task(
        conn,
        user_id=ctx.user_id,
        course_id=course_id,
        title=clean_title,
        deadline=format_iso_date(due),
        importance=clean_importance,
        estimated_effort=clean_effort,
        remaining_effort=clean_remaining,
        status=clean_status,
        priority_score=score,
    )


def list_tasks(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    course_id: int | None = None,
    status: str | None = None,
    reference_date: date | None = None,
    refresh_scores: bool = True,
    completed_last: bool = True,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """List student tasks, optionally enriched and ordered by live U/I/E priority."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    clean_status = _validate_status(status) if status is not None else None
    tasks = task_repo.list_tasks(
        conn, user_id=ctx.user_id, course_id=course_id, status=clean_status
    )
    if refresh_scores:
        return priority_service.rank_tasks(
            tasks, reference_date=reference_date, completed_last=completed_last
        )
    return tasks


def get_task(
    conn: sqlite3.Connection,
    token: str | None,
    task_id: int,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Retrieve a single task owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    task = task_repo.get_task(conn, user_id=ctx.user_id, task_id=task_id)
    if task is None:
        raise NotFoundError("Task not found.")
    return task


def update_task(
    conn: sqlite3.Connection,
    token: str | None,
    task_id: int,
    *,
    course_id: int,
    title: str,
    deadline: str | date,
    importance: int,
    estimated_effort: float,
    remaining_effort: float | None,
    status: str,
    reference_date: date | None = None,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Update a student-owned task, enforcing prerequisite completion rules."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    existing = task_repo.get_task(conn, user_id=ctx.user_id, task_id=task_id)
    if existing is None:
        raise NotFoundError("Task not found.")
    if course_repo.get_course(conn, user_id=ctx.user_id, course_id=course_id) is None:
        raise NotFoundError("Selected course was not found.")

    clean_title = _validate_title(title)
    due = parse_iso_date(deadline)
    clean_importance = priority_service.validate_importance(importance)
    clean_effort = priority_service.validate_effort(estimated_effort)
    clean_status = _validate_status(status)

    if clean_status == "Completed":
        _assert_can_complete(conn, user_id=ctx.user_id, task_id=task_id)
    elif existing["status"] == "Completed":
        _assert_can_reopen(conn, user_id=ctx.user_id, task_id=task_id)

    clean_remaining = _validate_remaining_effort(
        remaining_effort, clean_effort, clean_status
    )
    score = priority_service.calculate_priority(
        due, clean_importance, clean_effort, reference_date=reference_date
    )

    updated = task_repo.update_task(
        conn,
        user_id=ctx.user_id,
        task_id=task_id,
        course_id=course_id,
        title=clean_title,
        deadline=format_iso_date(due),
        importance=clean_importance,
        estimated_effort=clean_effort,
        remaining_effort=clean_remaining,
        status=clean_status,
        priority_score=score,
    )
    assert updated is not None
    return updated


def update_status(
    conn: sqlite3.Connection,
    token: str | None,
    task_id: int,
    new_status: str,
    *,
    remaining_effort: float | None = None,
    reference_date: date | None = None,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Transition a task's status while enforcing BR-01 prerequisite completion."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    existing = task_repo.get_task(conn, user_id=ctx.user_id, task_id=task_id)
    if existing is None:
        raise NotFoundError("Task not found.")

    clean_status = _validate_status(new_status)
    if clean_status == "Completed":
        _assert_can_complete(conn, user_id=ctx.user_id, task_id=task_id)
        new_remaining = 0.0
    else:
        if existing["status"] == "Completed":
            _assert_can_reopen(conn, user_id=ctx.user_id, task_id=task_id)
        if remaining_effort is not None:
            new_remaining = _validate_remaining_effort(
                remaining_effort, float(existing["estimated_effort"]), clean_status
            )
        elif float(existing["remaining_effort"]) == 0.0:
            new_remaining = float(existing["estimated_effort"])
        else:
            new_remaining = float(existing["remaining_effort"])

    score = priority_service.calculate_priority(
        existing["deadline"],
        int(existing["importance"]),
        float(existing["estimated_effort"]),
        reference_date=reference_date,
    )
    updated = task_repo.update_status_and_effort(
        conn,
        user_id=ctx.user_id,
        task_id=task_id,
        status=clean_status,
        remaining_effort=new_remaining,
        priority_score=score,
    )
    assert updated is not None
    return updated


def delete_task(
    conn: sqlite3.Connection,
    token: str | None,
    task_id: int,
    *,
    jwt_handler: JWTHandler | None = None,
) -> bool:
    """Delete a task owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    deleted = task_repo.delete_task(conn, user_id=ctx.user_id, task_id=task_id)
    if not deleted:
        raise NotFoundError("Task not found.")
    return True
