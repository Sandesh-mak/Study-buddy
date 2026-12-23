"""Privacy-preserving administrator oversight service (FR-10, NFR-08).

IMPORTANT: This module strictly queries ONLY user account metadata and aggregate
counts via user_repo. It never imports or accesses course, task, dependency,
availability, or schedule repositories.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import user_repo
from utils.exceptions import ConflictError, NotFoundError, ValidationError

VALID_ROLES = {"student", "admin"}


def _sanitize_account(user: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in user.items() if k != "password_hash"}


def get_system_summary(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, int]:
    """Return aggregate non-private system account counts (Admin only)."""
    require_role(conn, token, ["admin"], jwt_handler=jwt_handler)
    return user_repo.get_account_summary(conn)


def list_accounts(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """List non-sensitive account metadata without password hashes or coursework."""
    require_role(conn, token, ["admin"], jwt_handler=jwt_handler)
    return user_repo.list_accounts_metadata(conn)


def set_account_active(
    conn: sqlite3.Connection,
    token: str | None,
    target_user_id: int,
    is_active: bool,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Activate or deactivate a user account (prevents self-lockout)."""
    ctx = require_role(conn, token, ["admin"], jwt_handler=jwt_handler)
    if ctx.user_id == int(target_user_id) and not bool(is_active):
        raise ConflictError("Administrators cannot deactivate their own active account.")

    target = user_repo.get_by_id(conn, int(target_user_id))
    if target is None:
        raise NotFoundError("Target user account not found.")

    user_repo.set_active_status(conn, int(target_user_id), bool(is_active))
    updated = user_repo.get_by_id(conn, int(target_user_id))
    assert updated is not None
    return _sanitize_account(updated)


def set_account_role(
    conn: sqlite3.Connection,
    token: str | None,
    target_user_id: int,
    new_role: str,
    *,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Update a user's authorization role (prevents self-demotion)."""
    ctx = require_role(conn, token, ["admin"], jwt_handler=jwt_handler)
    if not isinstance(new_role, str) or new_role.strip().lower() not in VALID_ROLES:
        raise ValidationError("Role must be 'student' or 'admin'.")
    clean_role = new_role.strip().lower()

    if ctx.user_id == int(target_user_id) and clean_role != "admin":
        raise ConflictError("Administrators cannot demote their own account.")

    target = user_repo.get_by_id(conn, int(target_user_id))
    if target is None:
        raise NotFoundError("Target user account not found.")

    user_repo.set_role(conn, int(target_user_id), clean_role)
    updated = user_repo.get_by_id(conn, int(target_user_id))
    assert updated is not None
    return _sanitize_account(updated)
