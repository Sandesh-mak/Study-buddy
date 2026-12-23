"""Streamlit session state and JWT lifecycle helpers (FR-11, NFR-08)."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator, MutableMapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from auth import auth_service
from database.connection import database_session
from database.schema import initialize_database
from utils.config import load_settings

AUTH_KEYS: tuple[str, ...] = (
    "jwt_token",
    "user_id",
    "username",
    "user_email",
    "user_role",
    "preferred_session_hours",
)

FLASH_KEYS: tuple[str, ...] = (
    "flash_error",
    "flash_success",
    "flash_info",
)

_INITIALIZED_DBS: set[str] = set()


def init_session_state(state: MutableMapping[str, Any]) -> None:
    """Ensure expected authentication and flash keys exist with safe defaults."""
    for key in AUTH_KEYS:
        if key not in state:
            state[key] = None
    for key in FLASH_KEYS:
        if key not in state:
            state[key] = None


def set_auth_session(
    state: MutableMapping[str, Any],
    *,
    access_token: str,
    user: dict[str, Any],
) -> None:
    """Store verified login state inside session storage."""
    state["jwt_token"] = access_token
    state["user_id"] = int(user["id"])
    state["username"] = str(user["username"])
    state["user_email"] = str(user["email"])
    state["user_role"] = str(user["role"]).lower()
    state["preferred_session_hours"] = float(user.get("preferred_session_hours", 1.5))


def clear_session(state: MutableMapping[str, Any]) -> dict[str, str]:
    """Remove all JWT and user-identity keys from session state (FR-11.1)."""
    for key in AUTH_KEYS:
        state.pop(key, None)
    return auth_service.logout_notice()


def get_token(state: MutableMapping[str, Any]) -> str | None:
    """Return the active JWT token string, or None if logged out."""
    token = state.get("jwt_token")
    return token if isinstance(token, str) and token.strip() else None


def get_user_role(state: MutableMapping[str, Any]) -> str | None:
    """Return the current session role ('student' or 'admin'), or None."""
    role = state.get("user_role")
    return str(role).lower() if role else None


def get_username(state: MutableMapping[str, Any]) -> str | None:
    """Return the logged-in username, or None."""
    username = state.get("username")
    return str(username) if username else None


def is_authenticated(state: MutableMapping[str, Any]) -> bool:
    """Return True when a non-empty JWT token and role are present in session."""
    return get_token(state) is not None and get_user_role(state) in {"student", "admin"}


def set_flash(state: MutableMapping[str, Any], level: str, message: str) -> None:
    """Queue a one-shot message to display after the next Streamlit rerun."""
    key = f"flash_{level}"
    if key in FLASH_KEYS:
        state[key] = message


def expire_and_redirect(message: str) -> None:
    """Clear stale auth keys, queue session error message, and rerun to login."""
    import streamlit as st

    clear_session(st.session_state)
    set_flash(st.session_state, "error", message)
    st.rerun()


def ensure_local_db_ready(db_path: str | Path | None = None) -> str:
    """Resolve and idempotently initialize the local SQLite database file."""
    settings = load_settings()
    resolved = settings.resolve_database_path(str(db_path) if db_path else None)
    if resolved == ":memory:":
        return resolved

    file_exists = Path(resolved).exists()
    if resolved not in _INITIALIZED_DBS or not file_exists:
        with database_session(resolved) as conn:
            initialize_database(conn)
        _INITIALIZED_DBS.add(resolved)
    return resolved


@contextmanager
def open_app_db(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    """Open a scoped SQLite session against the configured app database."""
    resolved = ensure_local_db_ready(db_path)
    with database_session(resolved) as conn:
        yield conn
