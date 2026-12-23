"""User-scoped data-access repository for generated study schedules."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ValidationError


def replace_schedule(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    allocations: list[dict[str, Any]],
    unschedulable: list[dict[str, Any]],
    generated_at: str,
) -> None:
    """Atomically replace a user's schedule allocations and unschedulable report."""
    try:
        with conn:
            conn.execute(
                "DELETE FROM schedule_allocations WHERE user_id = ?", (user_id,)
            )
            conn.execute(
                "DELETE FROM schedule_unschedulable WHERE user_id = ?", (user_id,)
            )

            for block in allocations:
                conn.execute(
                    """
                    INSERT INTO schedule_allocations (
                        user_id, task_id, study_date, session_index,
                        allocated_hours, generated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        int(block["task_id"]),
                        block["study_date"],
                        int(block["session_index"]),
                        round(float(block["allocated_hours"]), 2),
                        generated_at,
                    ),
                )

            for item in unschedulable:
                conn.execute(
                    """
                    INSERT INTO schedule_unschedulable (
                        user_id, task_id, remaining_unscheduled_hours,
                        reason, generated_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        int(item["task_id"]),
                        round(float(item["remaining_unscheduled_hours"]), 2),
                        item["reason"].strip(),
                        generated_at,
                    ),
                )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Schedule persistence failed: {exc}") from exc


def get_allocations(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, Any]]:
    """Fetch stored schedule allocations for user_id with optional date window."""
    clauses = ["sa.user_id = ?"]
    params: list[Any] = [user_id]
    if start_date is not None:
        clauses.append("sa.study_date >= ?")
        params.append(start_date)
    if end_date is not None:
        clauses.append("sa.study_date <= ?")
        params.append(end_date)

    where_sql = " AND ".join(clauses)
    rows = conn.execute(
        f"""
        SELECT
            sa.id, sa.user_id, sa.task_id,
            t.title AS task_title, t.deadline AS task_deadline,
            t.priority_score, c.course_code,
            sa.study_date, sa.session_index, sa.allocated_hours,
            sa.generated_at
        FROM schedule_allocations sa
        JOIN tasks t ON t.id = sa.task_id AND t.user_id = sa.user_id
        JOIN courses c ON c.id = t.course_id AND c.user_id = sa.user_id
        WHERE {where_sql}
        ORDER BY sa.study_date ASC, sa.session_index ASC, sa.id ASC
        """,
        tuple(params),
    ).fetchall()
    return [dict(r) for r in rows]


def get_unschedulable(
    conn: sqlite3.Connection, *, user_id: int
) -> list[dict[str, Any]]:
    """Fetch tasks explicitly flagged as unschedulable in the latest run."""
    rows = conn.execute(
        """
        SELECT
            su.id, su.user_id, su.task_id,
            t.title AS task_title, t.deadline AS task_deadline,
            t.priority_score, c.course_code,
            su.remaining_unscheduled_hours, su.reason, su.generated_at
        FROM schedule_unschedulable su
        JOIN tasks t ON t.id = su.task_id AND t.user_id = su.user_id
        JOIN courses c ON c.id = t.course_id AND c.user_id = su.user_id
        WHERE su.user_id = ?
        ORDER BY t.deadline ASC, t.priority_score DESC, su.id ASC
        """,
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def clear_schedule(conn: sqlite3.Connection, *, user_id: int) -> None:
    """Remove stored schedule snapshot for user_id."""
    with conn:
        conn.execute(
            "DELETE FROM schedule_allocations WHERE user_id = ?", (user_id,)
        )
        conn.execute(
            "DELETE FROM schedule_unschedulable WHERE user_id = ?", (user_id,)
        )
