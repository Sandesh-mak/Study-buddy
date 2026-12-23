"""Registration, password hashing (bcrypt), login, and session helpers (FR-08, FR-09, FR-11)."""

from __future__ import annotations

import re
import sqlite3
from typing import Any

import bcrypt

from auth.jwt_handler import JWTHandler
from repositories import user_repo
from utils.exceptions import AuthenticationError, ConflictError, ValidationError

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9._-]{3,30}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using salted bcrypt."""
    if not isinstance(plain_password, str) or not plain_password:
        raise ValidationError("Password cannot be empty.")
    pw_bytes = plain_password.encode("utf-8")
    if len(pw_bytes) > MAX_PASSWORD_BYTES:
        raise ValidationError("Password must be 72 bytes or fewer.")
    return bcrypt.hashpw(pw_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Safely verify a plaintext password against a stored bcrypt hash."""
    if not isinstance(plain_password, str) or not isinstance(password_hash, str):
        return False
    if not plain_password or not password_hash:
        return False
    try:
        pw_bytes = plain_password.encode("utf-8")
        if len(pw_bytes) > MAX_PASSWORD_BYTES:
            return False
        return bcrypt.checkpw(pw_bytes, password_hash.encode("utf-8"))
    except ValueError:
        return False


def _sanitize_user(user: dict[str, Any]) -> dict[str, Any]:
    """Strip password_hash before returning user records outside auth internals."""
    return {k: v for k, v in user.items() if k != "password_hash"}


def register_student(
    conn: sqlite3.Connection,
    *,
    username: str,
    email: str,
    password: str,
    preferred_session_hours: float = 1.5,
) -> dict[str, Any]:
    """Validate inputs, hash password, and create a new student account."""
    if not isinstance(username, str) or not USERNAME_PATTERN.match(username.strip()):
        raise ValidationError(
            "Username must be 3-30 characters (letters, numbers, '.', '_', '-')."
        )
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
        raise ValidationError("Please enter a valid email address.")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if not (0.5 <= float(preferred_session_hours) <= 3.0):
        raise ValidationError(
            "Preferred study-session length must be between 0.5 and 3.0 hours."
        )

    norm_username = username.strip().lower()
    norm_email = email.strip().lower()
    if user_repo.exists_username_or_email(conn, norm_username, norm_email):
        raise ConflictError("Username or email is already registered.")

    pw_hash = hash_password(password)
    created = user_repo.create_user(
        conn,
        username=norm_username,
        email=norm_email,
        password_hash=pw_hash,
        role="student",
        preferred_session_hours=float(preferred_session_hours),
        is_active=1,
    )
    return _sanitize_user(created)


def login(
    conn: sqlite3.Connection,
    *,
    identifier: str,
    password: str,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, Any]:
    """Verify credentials and return signed JWT alongside sanitized user metadata."""
    if not isinstance(identifier, str) or not identifier.strip():
        raise AuthenticationError("Invalid username/email or password.")
    if not isinstance(password, str) or not password:
        raise AuthenticationError("Invalid username/email or password.")

    user = user_repo.get_by_identifier(conn, identifier.strip())
    if user is None or not verify_password(password, user["password_hash"]):
        raise AuthenticationError("Invalid username/email or password.")
    if int(user["is_active"]) != 1:
        raise AuthenticationError("Account is inactive. Contact an administrator.")

    handler = jwt_handler or JWTHandler.from_settings()
    token = handler.create_access_token(int(user["id"]), str(user["role"]))
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _sanitize_user(user),
    }


def logout_notice() -> dict[str, str]:
    """Return stateless logout guidance; UI session layer must clear stored JWT."""
    return {
        "status": "logged_out",
        "message": "Clear the locally stored JWT and authentication state to finish logout.",
    }
