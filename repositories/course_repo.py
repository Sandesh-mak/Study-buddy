"""User-scoped data-access repository for academic courses."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ConflictError, ValidationError
from utils.time_helpers import utc_now_iso


def create_course(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    course_code: str,
    course_name: str,
) -> dict[str, Any]:
    """Create a course owned by user_id."""
    try:
        cursor = conn.execute(
            """
            INSERT INTO courses (user_id, course_code, course_name, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, course_code.strip().upper(), course_name.strip(), utc_now_iso()),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "unique" in msg:
            raise ConflictError(
                f"Course code '{course_code.strip().upper()}' already exists."
            ) from exc
        raise ValidationError(f"Invalid course data: {exc}") from exc

    course = get_course(conn, user_id=user_id, course_id=cursor.lastrowid)
    assert course is not None
    return course


def list_courses(conn: sqlite3.Connection, *, user_id: int) -> list[dict[str, Any]]:
    """List all courses owned by user_id ordered by course code."""
    rows = conn.execute(
        """
        SELECT id, user_id, course_code, course_name, created_at
        FROM courses
        WHERE user_id = ?
        ORDER BY course_code ASC
        """,
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_course(
    conn: sqlite3.Connection, *, user_id: int, course_id: int
) -> dict[str, Any] | None:
    """Fetch a single course strictly scoped to user_id."""
    row = conn.execute(
        """
        SELECT id, user_id, course_code, course_name, created_at
        FROM courses
        WHERE id = ? AND user_id = ?
        """,
        (course_id, user_id),
    ).fetchone()
    return dict(row) if row is not None else None


def update_course(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    course_id: int,
    course_code: str,
    course_name: str,
) -> dict[str, Any] | None:
    """Update a course belonging to user_id; returns None if not found."""
    try:
        cursor = conn.execute(
            """
            UPDATE courses
            SET course_code = ?, course_name = ?
            WHERE id = ? AND user_id = ?
            """,
            (course_code.strip().upper(), course_name.strip(), course_id, user_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        if "unique" in str(exc).lower():
            raise ConflictError(
                f"Course code '{course_code.strip().upper()}' already exists."
            ) from exc
        raise ValidationError(f"Invalid course update: {exc}") from exc

    if cursor.rowcount == 0:
        return None
    return get_course(conn, user_id=user_id, course_id=course_id)


def delete_course(conn: sqlite3.Connection, *, user_id: int, course_id: int) -> bool:
    """Delete a course owned by user_id (cascades to its tasks)."""
    cursor = conn.execute(
        "DELETE FROM courses WHERE id = ? AND user_id = ?",
        (course_id, user_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def count_courses(conn: sqlite3.Connection, *, user_id: int) -> int:
    """Return total courses owned by user_id."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM courses WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    return int(row["cnt"])
