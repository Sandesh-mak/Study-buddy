"""User-scoped data-access repository for prerequisite task dependencies."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ConflictError, ValidationError


def add_dependency(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    prerequisite_task_id: int,
) -> None:
    """Insert a directed dependency link (task depends on prerequisite)."""
    if task_id == prerequisite_task_id:
        raise ConflictError("Self-dependency is not allowed.")
    try:
        conn.execute(
            """
            INSERT INTO task_dependencies (task_id, prerequisite_task_id, user_id)
            VALUES (?, ?, ?)
            """,
            (task_id, prerequisite_task_id, user_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "unique" in msg or "primary key" in msg:
            raise ConflictError("This dependency already exists.") from exc
        if "check" in msg:
            raise ConflictError("Self-dependency is not allowed.") from exc
        raise ValidationError(
            "Both tasks must exist and belong to the authenticated user."
        ) from exc


def remove_dependency(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    prerequisite_task_id: int,
) -> bool:
    """Remove an existing dependency link owned by user_id."""
    cursor = conn.execute(
        """
        DELETE FROM task_dependencies
        WHERE user_id = ? AND task_id = ? AND prerequisite_task_id = ?
        """,
        (user_id, task_id, prerequisite_task_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def get_prerequisites(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> list[dict[str, Any]]:
    """Return prerequisite tasks for a given user-owned task."""
    rows = conn.execute(
        """
        SELECT
            p.id, p.title, p.course_id, p.deadline, p.status, p.remaining_effort
        FROM task_dependencies d
        JOIN tasks p
          ON p.id = d.prerequisite_task_id AND p.user_id = d.user_id
        WHERE d.user_id = ? AND d.task_id = ?
        ORDER BY p.deadline ASC, p.id ASC
        """,
        (user_id, task_id),
    ).fetchall()
    return [dict(r) for r in rows]


def get_incomplete_prerequisites(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> list[dict[str, Any]]:
    """Return prerequisites whose status is not 'Completed'."""
    rows = conn.execute(
        """
        SELECT p.id, p.title, p.deadline, p.status
        FROM task_dependencies d
        JOIN tasks p
          ON p.id = d.prerequisite_task_id AND p.user_id = d.user_id
        WHERE d.user_id = ? AND d.task_id = ? AND p.status != 'Completed'
        ORDER BY p.deadline ASC, p.id ASC
        """,
        (user_id, task_id),
    ).fetchall()
    return [dict(r) for r in rows]


def get_dependents(
    conn: sqlite3.Connection, *, user_id: int, prerequisite_task_id: int
) -> list[dict[str, Any]]:
    """Return tasks that depend on prerequisite_task_id."""
    rows = conn.execute(
        """
        SELECT t.id, t.title, t.course_id, t.deadline, t.status
        FROM task_dependencies d
        JOIN tasks t ON t.id = d.task_id AND t.user_id = d.user_id
        WHERE d.user_id = ? AND d.prerequisite_task_id = ?
        ORDER BY t.deadline ASC, t.id ASC
        """,
        (user_id, prerequisite_task_id),
    ).fetchall()
    return [dict(r) for r in rows]


def get_all_edges(
    conn: sqlite3.Connection, *, user_id: int
) -> list[tuple[int, int]]:
    """Return all (task_id, prerequisite_task_id) edges for user_id."""
    rows = conn.execute(
        """
        SELECT task_id, prerequisite_task_id
        FROM task_dependencies
        WHERE user_id = ?
        ORDER BY task_id ASC, prerequisite_task_id ASC
        """,
        (user_id,),
    ).fetchall()
    return [(int(r["task_id"]), int(r["prerequisite_task_id"])) for r in rows]


def get_detailed_dependencies(
    conn: sqlite3.Connection, *, user_id: int
) -> list[dict[str, Any]]:
    """Return rich dependency records for dashboards and conflict checks."""
    rows = conn.execute(
        """
        SELECT
            d.task_id,
            t.title AS task_title,
            t.deadline AS task_deadline,
            t.status AS task_status,
            tc.course_code AS task_course_code,
            d.prerequisite_task_id,
            p.title AS prerequisite_title,
            p.deadline AS prerequisite_deadline,
            p.status AS prerequisite_status,
            pc.course_code AS prerequisite_course_code
        FROM task_dependencies d
        JOIN tasks t ON t.id = d.task_id AND t.user_id = d.user_id
        JOIN courses tc ON tc.id = t.course_id AND tc.user_id = d.user_id
        JOIN tasks p ON p.id = d.prerequisite_task_id AND p.user_id = d.user_id
        JOIN courses pc ON pc.id = p.course_id AND pc.user_id = d.user_id
        WHERE d.user_id = ?
        ORDER BY t.deadline ASC, d.task_id ASC, d.prerequisite_task_id ASC
        """,
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]
