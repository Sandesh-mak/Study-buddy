"""User-scoped data-access repository for daily study capacity."""

from __future__ import annotations

import sqlite3
from typing import Any

from utils.exceptions import ValidationError


def upsert_day_availability(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    day_of_week: int,
    available_hours: float,
) -> dict[str, Any]:
    """Insert or update available study hours for a weekday (0=Monday..6=Sunday)."""
    try:
        conn.execute(
            """
            INSERT INTO study_availability (user_id, day_of_week, available_hours)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, day_of_week)
            DO UPDATE SET available_hours = excluded.available_hours
            """,
            (user_id, int(day_of_week), float(available_hours)),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValidationError(
            "day_of_week must be 0-6 and available_hours must be 0-24."
        ) from exc

    row = conn.execute(
        """
        SELECT id, user_id, day_of_week, available_hours
        FROM study_availability
        WHERE user_id = ? AND day_of_week = ?
        """,
        (user_id, int(day_of_week)),
    ).fetchone()
    assert row is not None
    return dict(row)


def set_weekly_availability(
    conn: sqlite3.Connection, *, user_id: int, hours_by_day: dict[int, float]
) -> list[dict[str, Any]]:
    """Atomically upsert multiple weekday capacity rows for user_id."""
    try:
        with conn:
            for day_idx, hours in hours_by_day.items():
                conn.execute(
                    """
                    INSERT INTO study_availability (user_id, day_of_week, available_hours)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, day_of_week)
                    DO UPDATE SET available_hours = excluded.available_hours
                    """,
                    (user_id, int(day_idx), float(hours)),
                )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(
            "Weekday must be 0-6 and available hours must be between 0 and 24."
        ) from exc
    return get_availability(conn, user_id=user_id)


def get_availability(
    conn: sqlite3.Connection, *, user_id: int
) -> list[dict[str, Any]]:
    """Return configured weekday availability records sorted Monday to Sunday."""
    rows = conn.execute(
        """
        SELECT id, user_id, day_of_week, available_hours
        FROM study_availability
        WHERE user_id = ?
        ORDER BY day_of_week ASC
        """,
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_availability_map(
    conn: sqlite3.Connection, *, user_id: int
) -> dict[int, float]:
    """Return a full 0..6 mapping of weekday -> available_hours (defaults to 0.0)."""
    result = {day: 0.0 for day in range(7)}
    for row in get_availability(conn, user_id=user_id):
        result[int(row["day_of_week"])] = float(row["available_hours"])
    return result
