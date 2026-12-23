"""Unit tests for RBAC, ownership isolation, and admin privacy (FR-10, NFR-08)."""

from __future__ import annotations

from datetime import date, timedelta
import sqlite3

import pytest

from auth.authorization import require_auth, require_role
from auth.jwt_handler import JWTHandler
from services import admin_service, course_service, dependency_service, task_service
from utils.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
)


def test_require_auth_returns_context_and_rejects_deactivated_user(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
) -> None:
    alice = user_factory("alice_authz", "alice_authz@uni.edu")
    ctx = require_auth(db_conn, alice["token"], jwt_handler=jwt_handler)
    assert ctx.user_id == alice["user"]["id"]
    assert ctx.username == "alice_authz"
    assert ctx.role == "student"

    db_conn.execute(
        "UPDATE users SET is_active = 0 WHERE id = ?", (alice["user"]["id"],)
    )
    db_conn.commit()
    with pytest.raises((AuthenticationError, AuthorizationError)):
        require_auth(db_conn, alice["token"], jwt_handler=jwt_handler)


def test_role_restrictions_enforce_student_and_admin_boundaries(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
) -> None:
    student = user_factory("std_rbac", "std_rbac@uni.edu", role="student")
    admin = user_factory("adm_rbac", "adm_rbac@uni.edu", role="admin")

    s_ctx = require_role(
        db_conn, student["token"], ["student"], jwt_handler=jwt_handler
    )
    assert s_ctx.role == "student"

    with pytest.raises(AuthorizationError):
        admin_service.get_system_summary(
            db_conn, student["token"], jwt_handler=jwt_handler
        )
    with pytest.raises(AuthorizationError):
        admin_service.list_accounts(
            db_conn, student["token"], jwt_handler=jwt_handler
        )
    with pytest.raises(AuthorizationError):
        admin_service.set_account_active(
            db_conn,
            student["token"],
            student["user"]["id"],
            False,
            jwt_handler=jwt_handler,
        )

    # Admin allowed on metadata-only oversight, denied on student coursework (NFR-08)
    summary = admin_service.get_system_summary(
        db_conn, admin["token"], jwt_handler=jwt_handler
    )
    assert summary["total_users"] == 2
    assert summary["student_count"] == 1
    assert summary["admin_count"] == 1

    accounts = admin_service.list_accounts(
        db_conn, admin["token"], jwt_handler=jwt_handler
    )
    assert len(accounts) == 2
    assert all("password_hash" not in acc for acc in accounts)

    with pytest.raises(AuthorizationError):
        course_service.list_courses(db_conn, admin["token"], jwt_handler=jwt_handler)
    with pytest.raises(AuthorizationError):
        task_service.list_tasks(db_conn, admin["token"], jwt_handler=jwt_handler)
    with pytest.raises(AuthorizationError):
        dependency_service.list_dependencies(
            db_conn, admin["token"], jwt_handler=jwt_handler
        )


def test_admin_self_deactivation_and_demotion_blocked(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
) -> None:
    admin = user_factory("adm_self", "adm_self@uni.edu", role="admin")
    admin_id = admin["user"]["id"]

    with pytest.raises(ConflictError):
        admin_service.set_account_active(
            db_conn, admin["token"], admin_id, False, jwt_handler=jwt_handler
        )
    with pytest.raises(ConflictError):
        admin_service.set_account_role(
            db_conn, admin["token"], admin_id, "student", jwt_handler=jwt_handler
        )


def test_ownership_checks_block_cross_user_record_access(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("alice_iso", "alice_iso@uni.edu")
    bob = user_factory("bob_iso", "bob_iso@uni.edu")

    course = course_service.create_course(
        db_conn,
        alice["token"],
        course_code="CS-101",
        course_name="Intro to CS",
        jwt_handler=jwt_handler,
    )
    task = task_service.create_task(
        db_conn,
        alice["token"],
        course_id=course["id"],
        title="Private Alice Lab",
        deadline=ref_date + timedelta(days=3),
        importance=4,
        estimated_effort=3.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )

    with pytest.raises(NotFoundError):
        course_service.get_course(
            db_conn, bob["token"], course["id"], jwt_handler=jwt_handler
        )
    with pytest.raises(NotFoundError):
        course_service.update_course(
            db_conn,
            bob["token"],
            course["id"],
            course_code="HACK",
            course_name="Hacked",
            jwt_handler=jwt_handler,
        )
    with pytest.raises(NotFoundError):
        course_service.delete_course(
            db_conn, bob["token"], course["id"], jwt_handler=jwt_handler
        )

    with pytest.raises(NotFoundError):
        task_service.get_task(
            db_conn, bob["token"], task["id"], jwt_handler=jwt_handler
        )
    with pytest.raises(NotFoundError):
        task_service.update_status(
            db_conn, bob["token"], task["id"], "Completed", jwt_handler=jwt_handler
        )
    with pytest.raises(NotFoundError):
        task_service.delete_task(
            db_conn, bob["token"], task["id"], jwt_handler=jwt_handler
        )

    alice_task = task_service.get_task(
        db_conn, alice["token"], task["id"], jwt_handler=jwt_handler
    )
    assert alice_task["title"] == "Private Alice Lab"
    assert alice_task["status"] == "Pending"
