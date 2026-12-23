"""User-scoped data-access repository for academic tasks."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ValidationError
from utils.time_helpers import utc_now_iso


def create_task(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    course_id: int,
    title: str,
    deadline: str,
    importance: int,
    estimated_effort: float,
    remaining_effort: float,
    status: str = "Pending",
    priority_score: float = 0.0,
) -> dict[str, Any]:
    """Insert a task strictly owned by user_id and belonging to user_id's course."""
    now = utc_now_iso()
    try:
        cursor = conn.execute(
            """
            INSERT INTO tasks (
                user_id, course_id, title, deadline, importance,
                estimated_effort, remaining_effort, status, priority_score,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                course_id,
                title.strip(),
                deadline,
                int(importance),
                float(estimated_effort),
                float(remaining_effort),
                status,
                round(float(priority_score), 2),
                now,
                now,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Task violates database constraint: {exc}") from exc

    task = get_task(conn, user_id=user_id, task_id=cursor.lastrowid)
    assert task is not None
    return task


def list_tasks(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    course_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List tasks owned by user_id with optional course and status filters."""
    clauses = ["t.user_id = ?"]
    params: list[Any] = [user_id]

    if course_id is not None:
        clauses.append("t.course_id = ?")
        params.append(course_id)
    if status is not None:
        clauses.append("t.status = ?")
        params.append(status)

    where_sql = " AND ".join(clauses)
    rows = conn.execute(
        f"""
        SELECT
            t.id, t.user_id, t.course_id,
            c.course_code, c.course_name,
            t.title, t.deadline, t.importance,
            t.estimated_effort, t.remaining_effort,
            t.status, t.priority_score,
            t.created_at, t.updated_at
        FROM tasks t
        JOIN courses c ON c.id = t.course_id AND c.user_id = t.user_id
        WHERE {where_sql}
        ORDER BY t.priority_score DESC, t.deadline ASC, t.id ASC
        """,
        tuple(params),
    ).fetchall()
    return [dict(r) for r in rows]


def get_task(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> dict[str, Any] | None:
    """Fetch a single task strictly scoped to user_id."""
    row = conn.execute(
        """
        SELECT
            t.id, t.user_id, t.course_id,
            c.course_code, c.course_name,
            t.title, t.deadline, t.importance,
            t.estimated_effort, t.remaining_effort,
            t.status, t.priority_score,
            t.created_at, t.updated_at
        FROM tasks t
        JOIN courses c ON c.id = t.course_id AND c.user_id = t.user_id
        WHERE t.id = ? AND t.user_id = ?
        """,
        (task_id, user_id),
    ).fetchone()
    return dict(row) if row is not None else None


def update_task(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    course_id: int,
    title: str,
    deadline: str,
    importance: int,
    estimated_effort: float,
    remaining_effort: float,
    status: str,
    priority_score: float,
) -> dict[str, Any] | None:
    """Update task fields strictly scoped to user_id; returns None if not found."""
    try:
        cursor = conn.execute(
            """
            UPDATE tasks
            SET course_id = ?,
                title = ?,
                deadline = ?,
                importance = ?,
                estimated_effort = ?,
                remaining_effort = ?,
                status = ?,
                priority_score = ?,
                updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                course_id,
                title.strip(),
                deadline,
                int(importance),
                float(estimated_effort),
                float(remaining_effort),
                status,
                round(float(priority_score), 2),
                utc_now_iso(),
                task_id,
                user_id,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Task update violates constraint: {exc}") from exc

    if cursor.rowcount == 0:
        return None
    return get_task(conn, user_id=user_id, task_id=task_id)


def update_status_and_effort(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    status: str,
    remaining_effort: float,
    priority_score: float | None = None,
) -> dict[str, Any] | None:
    """Update task status, remaining effort, and optionally priority score."""
    now = utc_now_iso()
    try:
        if priority_score is None:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = ?, remaining_effort = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (status, float(remaining_effort), now, task_id, user_id),
            )
        else:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET status = ?, remaining_effort = ?, priority_score = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    status,
                    float(remaining_effort),
                    round(float(priority_score), 2),
                    now,
                    task_id,
                    user_id,
                ),
            )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Invalid status or effort update: {exc}") from exc

    if cursor.rowcount == 0:
        return None
    return get_task(conn, user_id=user_id, task_id=task_id)


def update_priority_score(
    conn: sqlite3.Connection, *, user_id: int, task_id: int, priority_score: float
) -> bool:
    """Persist recalculated priority_score for a user-owned task."""
    cursor = conn.execute(
        """
        UPDATE tasks
        SET priority_score = ?, updated_at = ?
        WHERE id = ? AND user_id = ?
        """,
        (round(float(priority_score), 2), utc_now_iso(), task_id, user_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def delete_task(conn: sqlite3.Connection, *, user_id: int, task_id: int) -> bool:
    """Delete a task owned by user_id (cascades to dependencies and schedules)."""
    cursor = conn.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, user_id),
    )
    conn.commit()
    return cursor.rowcount > 0
