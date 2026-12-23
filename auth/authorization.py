"""Token verification, active-account check, and RBAC guards (FR-09, FR-10, NFR-08)."""

from __future__ import annotations

import sqlite3
from collections.abc import Collection
from dataclasses import dataclass

from auth.jwt_handler import JWTHandler
from repositories import user_repo
from utils.exceptions import AuthenticationError, AuthorizationError


@dataclass(frozen=True)
class AuthContext:
    """Verified caller identity extracted from JWT and checked against SQLite."""

    user_id: int
    username: str
    email: str
    role: str
    preferred_session_hours: float


def require_auth(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> AuthContext:
    """Validate JWT and verify the referenced account still exists and is active."""
    handler = jwt_handler or JWTHandler.from_settings()
    claims = handler.decode_and_verify_token(token)

    user = user_repo.get_by_id(conn, claims["user_id"])
    if user is None:
        raise AuthenticationError("Account no longer exists. Please log in again.")
    if int(user["is_active"]) != 1:
        raise AuthenticationError("Account is inactive. Please contact an administrator.")

    return AuthContext(
        user_id=int(user["id"]),
        username=str(user["username"]),
        email=str(user["email"]),
        role=str(user["role"]).lower(),
        preferred_session_hours=float(user["preferred_session_hours"]),
    )


def require_role(
    conn: sqlite3.Connection,
    token: str | None,
    allowed_roles: Collection[str],
    *,
    jwt_handler: JWTHandler | None = None,
) -> AuthContext:
    """Validate JWT, active status, and ensure the caller's role is permitted."""
    ctx = require_auth(conn, token, jwt_handler=jwt_handler)
    allowed = {r.strip().lower() for r in allowed_roles}
    if ctx.role not in allowed:
        raise AuthorizationError("You do not have permission to perform this action.")
    return ctx
