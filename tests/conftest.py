"""Isolated pytest fixtures for Study Buddy unit and integration tests."""

from __future__ import annotations

from datetime import date
import sqlite3
from typing import Any

import pytest

from auth.auth_service import login, register_student
from auth.jwt_handler import JWTHandler
from database.connection import get_connection
from database.schema import initialize_database

TEST_JWT_SECRET = "study-buddy-isolated-test-secret-key-2026"
TEST_REF_DATE = date(2026, 12, 21)  # Monday


@pytest.fixture(autouse=True)
def isolate_test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force isolated test-only config so tests never touch .env or study_buddy.db."""
    monkeypatch.setenv("JWT_SECRET", TEST_JWT_SECRET)
    monkeypatch.setenv("DATABASE_PATH", ":memory:")
    monkeypatch.setenv("TEST_DATABASE_PATH", ":memory:")


@pytest.fixture()
def db_conn() -> sqlite3.Connection:
    """Yield a fresh initialized in-memory SQLite database per test."""
    conn = get_connection(":memory:")
    initialize_database(conn)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture()
def jwt_handler() -> JWTHandler:
    """Return a test-only HS256 JWT handler."""
    return JWTHandler(secret=TEST_JWT_SECRET, algorithm="HS256", expiry_minutes=60)


@pytest.fixture()
def ref_date() -> date:
    """Deterministic reference date (Monday, 2026-12-21)."""
    return TEST_REF_DATE


@pytest.fixture()
def user_factory(db_conn: sqlite3.Connection, jwt_handler: JWTHandler):
    """Create isolated users (student or admin) and return user metadata + JWT."""

    def _create(
        username: str,
        email: str,
        password: str = "StrongPass123",
        *,
        role: str = "student",
        preferred_session_hours: float = 1.5,
    ) -> dict[str, Any]:
        user = register_student(
            db_conn,
            username=username,
            email=email,
            password=password,
            preferred_session_hours=preferred_session_hours,
        )
        if role == "admin":
            db_conn.execute(
                "UPDATE users SET role = 'admin' WHERE id = ?", (user["id"],)
            )
            db_conn.commit()
            user["role"] = "admin"
        auth = login(
            db_conn,
            identifier=username,
            password=password,
            jwt_handler=jwt_handler,
        )
        return {"user": user, "token": auth["access_token"], "password": password}

    return _create
