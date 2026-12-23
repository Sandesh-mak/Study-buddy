"""Data-access repository for user accounts and privacy-safe admin aggregates."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ConflictError, ValidationError
from utils.time_helpers import utc_now_iso


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def create_user(
    conn: sqlite3.Connection,
    *,
    username: str,
    email: str,
    password_hash: str,
    role: str = "student",
    preferred_session_hours: float = 1.5,
    is_active: int = 1,
) -> dict[str, Any]:
    """Insert a new user record and return the created row dictionary."""
    now = utc_now_iso()
    norm_username = username.strip().lower()
    norm_email = email.strip().lower()
    try:
        cursor = conn.execute(
            """
            INSERT INTO users (
                username, email, password_hash, role, is_active,
                preferred_session_hours, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                norm_username,
                norm_email,
                password_hash,
                role,
                int(is_active),
                float(preferred_session_hours),
                now,
                now,
            ),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "unique" in msg:
            raise ConflictError("Username or email is already registered.") from exc
        raise ValidationError(f"Invalid user data: {exc}") from exc

    user = get_by_id(conn, cursor.lastrowid)
    assert user is not None
    return user


def get_by_id(conn: sqlite3.Connection, user_id: int) -> dict[str, Any] | None:
    """Fetch a user by primary key (includes password_hash for internal auth use)."""
    row = conn.execute(
        """
        SELECT id, username, email, password_hash, role, is_active,
               preferred_session_hours, created_at, updated_at
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()
    return _row_to_dict(row)


def get_by_identifier(conn: sqlite3.Connection, identifier: str) -> dict[str, Any] | None:
    """Fetch a user by lowercase username or email."""
    norm = identifier.strip().lower()
    row = conn.execute(
        """
        SELECT id, username, email, password_hash, role, is_active,
               preferred_session_hours, created_at, updated_at
        FROM users
        WHERE username = ? OR email = ?
        """,
        (norm, norm),
    ).fetchone()
    return _row_to_dict(row)


def exists_username_or_email(
    conn: sqlite3.Connection, username: str, email: str
) -> bool:
    """Return True if either username or email already exists."""
    row = conn.execute(
        "SELECT 1 FROM users WHERE username = ? OR email = ? LIMIT 1",
        (username.strip().lower(), email.strip().lower()),
    ).fetchone()
    return row is not None


def update_preferred_session_hours(
    conn: sqlite3.Connection, user_id: int, hours: float
) -> bool:
    """Update a user's preferred study-session duration."""
    try:
        cursor = conn.execute(
            """
            UPDATE users
            SET preferred_session_hours = ?, updated_at = ?
            WHERE id = ?
            """,
            (float(hours), utc_now_iso(), user_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(
            "Preferred session length must be between 0.5 and 3.0 hours."
        ) from exc
    return cursor.rowcount > 0


def list_accounts_metadata(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return non-sensitive account metadata only (never returns password_hash)."""
    rows = conn.execute(
        """
        SELECT id, username, email, role, is_active,
               preferred_session_hours, created_at, updated_at
        FROM users
        ORDER BY id ASC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def get_account_summary(conn: sqlite3.Connection) -> dict[str, int]:
    """Return aggregate system-level account counts for Admin Dashboard (NFR-08)."""
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total_users,
            COALESCE(SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END), 0) AS active_users,
            COALESCE(SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END), 0) AS inactive_users,
            COALESCE(SUM(CASE WHEN role = 'student' THEN 1 ELSE 0 END), 0) AS student_count,
            COALESCE(SUM(CASE WHEN role = 'admin' THEN 1 ELSE 0 END), 0) AS admin_count
        FROM users
        """
    ).fetchone()
    return {
        "total_users": int(row["total_users"]),
        "active_users": int(row["active_users"]),
        "inactive_users": int(row["inactive_users"]),
        "student_count": int(row["student_count"]),
        "admin_count": int(row["admin_count"]),
    }


def set_active_status(
    conn: sqlite3.Connection, target_user_id: int, is_active: bool
) -> bool:
    """Activate or deactivate a user account."""
    cursor = conn.execute(
        "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?",
        (1 if is_active else 0, utc_now_iso(), target_user_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def set_role(conn: sqlite3.Connection, target_user_id: int, role: str) -> bool:
    """Update a user's authorization role ('student' or 'admin')."""
    try:
        cursor = conn.execute(
            "UPDATE users SET role = ?, updated_at = ? WHERE id = ?",
            (role, utc_now_iso(), target_user_id),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError("Role must be 'student' or 'admin'.") from exc
    return cursor.rowcount > 0


def delete_user(conn: sqlite3.Connection, user_id: int) -> bool:
    """Delete a user account (cascades to owned courses, tasks, and schedules)."""
    cursor = conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    return cursor.rowcount > 0
