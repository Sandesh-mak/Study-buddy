"""Authenticated, user-scoped course CRUD service (FR-01, NFR-08)."""

from __future__ import annotations

import sqlite3
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import course_repo
from utils.exceptions import NotFoundError, ValidationError


def _validate_course_fields(course_code: str, course_name: str) -> tuple[str, str]:
    if not isinstance(course_code, str) or not (2 <= len(course_code.strip()) <= 20):
        raise ValidationError("Course code must be between 2 and 20 characters.")
    if not isinstance(course_name, str) or not (2 <= len(course_name.strip()) <= 120):
        raise ValidationError("Course name must be between 2 and 120 characters.")
    return course_code.strip().upper(), course_name.strip()


def create_course(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    course_code: str,
    course_name: str,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Create a course owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    code, name = _validate_course_fields(course_code, course_name)
    return course_repo.create_course(
        conn, user_id=ctx.user_id, course_code=code, course_name=name
    )


def list_courses(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """List courses owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    return course_repo.list_courses(conn, user_id=ctx.user_id)


def get_course(
    conn: sqlite3.Connection,
    token: str | None,
    course_id: int,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Retrieve a single student-owned course or raise NotFoundError."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    course = course_repo.get_course(conn, user_id=ctx.user_id, course_id=course_id)
    if course is None:
        raise NotFoundError("Course not found.")
    return course


def update_course(
    conn: sqlite3.Connection,
    token: str | None,
    course_id: int,
    *,
    course_code: str,
    course_name: str,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Update a course owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    code, name = _validate_course_fields(course_code, course_name)
    updated = course_repo.update_course(
        conn,
        user_id=ctx.user_id,
        course_id=course_id,
        course_code=code,
        course_name=name,
    )
    if updated is None:
        raise NotFoundError("Course not found.")
    return updated


def delete_course(
    conn: sqlite3.Connection,
    token: str | None,
    course_id: int,
    *,
    jwt_handler: JWTHandler | None = None,
) -> bool:
    """Delete a course owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    deleted = course_repo.delete_course(conn, user_id=ctx.user_id, course_id=course_id)
    if not deleted:
        raise NotFoundError("Course not found.")
    return True
