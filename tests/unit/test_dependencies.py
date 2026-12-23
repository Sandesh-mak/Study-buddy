"""Unit tests for task dependencies, DFS cycle detection, and BR-01/BR-02 (FR-06)."""

from __future__ import annotations

from datetime import date, timedelta
import sqlite3
from typing import Any

import pytest

from auth.jwt_handler import JWTHandler
from services import course_service, dependency_service, task_service
from utils.exceptions import ConflictError, NotFoundError


def _setup_course_and_tasks(
    db_conn: sqlite3.Connection,
    token: str,
    jwt_handler: JWTHandler,
    ref_date: date,
    count: int = 3,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    course = course_service.create_course(
        db_conn,
        token,
        course_code="SE-301",
        course_name="Software Engineering",
        jwt_handler=jwt_handler,
    )
    tasks = []
    for i in range(1, count + 1):
        t = task_service.create_task(
            db_conn,
            token,
            course_id=course["id"],
            title=f"Task {i}",
            deadline=ref_date + timedelta(days=i + 1),
            importance=3,
            estimated_effort=2.0,
            reference_date=ref_date,
            jwt_handler=jwt_handler,
        )
        tasks.append(t)
    return course, tasks


def test_incomplete_prerequisite_blocks_completion_and_completed_permits_it(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("alice_dep", "alice_dep@uni.edu")
    token = alice["token"]
    _, (t_prereq, t_dep) = _setup_course_and_tasks(
        db_conn, token, jwt_handler, ref_date, count=2
    )

    dependency_service.add_dependency(
        db_conn,
        token,
        task_id=t_dep["id"],
        prerequisite_task_id=t_prereq["id"],
        jwt_handler=jwt_handler,
    )

    allowed, incomplete = dependency_service.can_complete_task(
        db_conn, user_id=alice["user"]["id"], task_id=t_dep["id"]
    )
    assert allowed is False
    assert [item["id"] for item in incomplete] == [t_prereq["id"]]

    # Blocked via both update_status and update_task
    with pytest.raises(ConflictError):
        task_service.update_status(
            db_conn,
            token,
            t_dep["id"],
            "Completed",
            reference_date=ref_date,
            jwt_handler=jwt_handler,
        )
    with pytest.raises(ConflictError):
        task_service.update_task(
            db_conn,
            token,
            t_dep["id"],
            course_id=t_dep["course_id"],
            title=t_dep["title"],
            deadline=t_dep["deadline"],
            importance=t_dep["importance"],
            estimated_effort=t_dep["estimated_effort"],
            remaining_effort=0.0,
            status="Completed",
            reference_date=ref_date,
            jwt_handler=jwt_handler,
        )

    # Complete prerequisite first, then dependent succeeds
    task_service.update_status(
        db_conn,
        token,
        t_prereq["id"],
        "Completed",
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    done_dep = task_service.update_status(
        db_conn,
        token,
        t_dep["id"],
        "Completed",
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    assert done_dep["status"] == "Completed"
    assert done_dep["remaining_effort"] == pytest.approx(0.0)


def test_reopening_prerequisite_blocked_while_dependent_completed(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("alice_reopen", "alice_reopen@uni.edu")
    token = alice["token"]
    _, (t_prereq, t_dep) = _setup_course_and_tasks(
        db_conn, token, jwt_handler, ref_date, count=2
    )
    dependency_service.add_dependency(
        db_conn,
        token,
        task_id=t_dep["id"],
        prerequisite_task_id=t_prereq["id"],
        jwt_handler=jwt_handler,
    )

    task_service.update_status(
        db_conn, token, t_prereq["id"], "Completed", reference_date=ref_date, jwt_handler=jwt_handler
    )
    task_service.update_status(
        db_conn, token, t_dep["id"], "Completed", reference_date=ref_date, jwt_handler=jwt_handler
    )

    can_reopen, completed_deps = dependency_service.can_reopen_task(
        db_conn, user_id=alice["user"]["id"], task_id=t_prereq["id"]
    )
    assert can_reopen is False
    assert [item["id"] for item in completed_deps] == [t_dep["id"]]

    # Reopening prerequisite while dependent is Completed must fail on both update paths
    with pytest.raises(ConflictError):
        task_service.update_status(
            db_conn, token, t_prereq["id"], "Pending", reference_date=ref_date, jwt_handler=jwt_handler
        )
    with pytest.raises(ConflictError):
        task_service.update_task(
            db_conn,
            token,
            t_prereq["id"],
            course_id=t_prereq["course_id"],
            title=t_prereq["title"],
            deadline=t_prereq["deadline"],
            importance=t_prereq["importance"],
            estimated_effort=t_prereq["estimated_effort"],
            remaining_effort=2.0,
            status="In Progress",
            reference_date=ref_date,
            jwt_handler=jwt_handler,
        )

    # Idempotent Completed -> Completed stays allowed
    same = task_service.update_status(
        db_conn, token, t_prereq["id"], "Completed", reference_date=ref_date, jwt_handler=jwt_handler
    )
    assert same["status"] == "Completed"

    # Reopen dependent first, then prerequisite succeeds
    task_service.update_status(
        db_conn, token, t_dep["id"], "In Progress", reference_date=ref_date, jwt_handler=jwt_handler
    )
    reopened = task_service.update_status(
        db_conn, token, t_prereq["id"], "Pending", reference_date=ref_date, jwt_handler=jwt_handler
    )
    assert reopened["status"] == "Pending"
    assert reopened["remaining_effort"] == pytest.approx(2.0)


def test_self_dependency_and_circular_chain_rejected(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("alice_cyc", "alice_cyc@uni.edu")
    token = alice["token"]
    _, (t1, t2, t3) = _setup_course_and_tasks(
        db_conn, token, jwt_handler, ref_date, count=3
    )

    # Self-dependency (t1 -> t1)
    assert dependency_service.has_cycle(
        db_conn,
        user_id=alice["user"]["id"],
        task_id=t1["id"],
        prerequisite_task_id=t1["id"],
    ) is True
    with pytest.raises(ConflictError):
        dependency_service.add_dependency(
            db_conn,
            token,
            task_id=t1["id"],
            prerequisite_task_id=t1["id"],
            jwt_handler=jwt_handler,
        )

    # Chain: t2 depends on t1, t3 depends on t2
    dependency_service.add_dependency(
        db_conn, token, task_id=t2["id"], prerequisite_task_id=t1["id"], jwt_handler=jwt_handler
    )
    dependency_service.add_dependency(
        db_conn, token, task_id=t3["id"], prerequisite_task_id=t2["id"], jwt_handler=jwt_handler
    )

    # Closing the 2-node loop (t1 -> t2) and 3-node loop (t1 -> t3) must fail
    with pytest.raises(ConflictError):
        dependency_service.add_dependency(
            db_conn, token, task_id=t1["id"], prerequisite_task_id=t2["id"], jwt_handler=jwt_handler
        )
    with pytest.raises(ConflictError):
        dependency_service.add_dependency(
            db_conn, token, task_id=t1["id"], prerequisite_task_id=t3["id"], jwt_handler=jwt_handler
        )


def test_cross_user_dependency_link_and_remove_blocked(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("alice_own", "alice_own@uni.edu")
    bob = user_factory("bob_own", "bob_own@uni.edu")
    _, (a1, a2) = _setup_course_and_tasks(
        db_conn, alice["token"], jwt_handler, ref_date, count=2
    )
    _, (b1,) = _setup_course_and_tasks(
        db_conn, bob["token"], jwt_handler, ref_date, count=1
    )

    with pytest.raises(NotFoundError):
        dependency_service.add_dependency(
            db_conn,
            bob["token"],
            task_id=b1["id"],
            prerequisite_task_id=a1["id"],
            jwt_handler=jwt_handler,
        )

    dependency_service.add_dependency(
        db_conn,
        alice["token"],
        task_id=a2["id"],
        prerequisite_task_id=a1["id"],
        jwt_handler=jwt_handler,
    )
    with pytest.raises(NotFoundError):
        dependency_service.remove_dependency(
            db_conn,
            bob["token"],
            task_id=a2["id"],
            prerequisite_task_id=a1["id"],
            jwt_handler=jwt_handler,
        )

    assert dependency_service.remove_dependency(
        db_conn,
        alice["token"],
        task_id=a2["id"],
        prerequisite_task_id=a1["id"],
        jwt_handler=jwt_handler,
    ) is True
