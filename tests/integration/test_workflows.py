"""End-to-end integration tests covering all 6 required multi-user workflows."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
import sqlite3

import jwt
import pytest

from auth import auth_service
from auth.jwt_handler import JWTHandler
from services import (
    analytics_service,
    course_service,
    dependency_service,
    priority_service,
    scheduler_service,
    task_service,
    workload_service,
)
from tests.conftest import TEST_JWT_SECRET
from utils.exceptions import AuthenticationError, ConflictError, NotFoundError


def test_flow1_register_login_jwt_and_access_protected_workflow(
    db_conn: sqlite3.Connection,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    created = auth_service.register_student(
        db_conn,
        username="int_student1",
        email="int_student1@uni.edu",
        password="IntegrationPass123",
        preferred_session_hours=1.5,
    )
    assert created["role"] == "student"

    session = auth_service.login(
        db_conn,
        identifier="int_student1",
        password="IntegrationPass123",
        jwt_handler=jwt_handler,
    )
    token = session["access_token"]
    assert token

    course = course_service.create_course(
        db_conn,
        token,
        course_code="CS-201",
        course_name="Data Structures",
        jwt_handler=jwt_handler,
    )
    task = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Lab 1: Linked Lists",
        deadline=ref_date + timedelta(days=3),
        importance=4,
        estimated_effort=2.5,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    metrics = analytics_service.get_student_metrics(
        db_conn, token, reference_date=ref_date, jwt_handler=jwt_handler
    )
    assert metrics["total_tasks"] == 1
    assert metrics["pending_tasks"] == 1
    assert task["course_code"] == "CS-201"


def test_flow2_cross_user_isolation_for_course_and_task(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    user_a = user_factory("int_user_a", "int_user_a@uni.edu")
    user_b = user_factory("int_user_b", "int_user_b@uni.edu")

    course_a = course_service.create_course(
        db_conn,
        user_a["token"],
        course_code="SE-301",
        course_name="Software Engineering",
        jwt_handler=jwt_handler,
    )
    task_a = task_service.create_task(
        db_conn,
        user_a["token"],
        course_id=course_a["id"],
        title="User A SRS Document",
        deadline=ref_date + timedelta(days=4),
        importance=5,
        estimated_effort=4.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )

    # User A can retrieve their own course and task; User B sees empty lists
    assert course_service.get_course(
        db_conn, user_a["token"], course_a["id"], jwt_handler=jwt_handler
    )["course_code"] == "SE-301"
    assert task_service.get_task(
        db_conn, user_a["token"], task_a["id"], jwt_handler=jwt_handler
    )["title"] == "User A SRS Document"
    assert len(course_service.list_courses(db_conn, user_b["token"], jwt_handler=jwt_handler)) == 0
    assert len(task_service.list_tasks(db_conn, user_b["token"], jwt_handler=jwt_handler)) == 0

    # User B cannot retrieve, update, or delete User A's course or task
    for fn in (
        lambda: course_service.get_course(db_conn, user_b["token"], course_a["id"], jwt_handler=jwt_handler),
        lambda: course_service.update_course(
            db_conn, user_b["token"], course_a["id"],
            course_code="XX-999", course_name="Tampered", jwt_handler=jwt_handler
        ),
        lambda: course_service.delete_course(db_conn, user_b["token"], course_a["id"], jwt_handler=jwt_handler),
        lambda: task_service.get_task(db_conn, user_b["token"], task_a["id"], jwt_handler=jwt_handler),
        lambda: task_service.update_task(
            db_conn, user_b["token"], task_a["id"],
            course_id=course_a["id"], title="Hacked",
            deadline=ref_date + timedelta(days=2), importance=1,
            estimated_effort=1.0, remaining_effort=1.0, status="Pending",
            reference_date=ref_date, jwt_handler=jwt_handler,
        ),
        lambda: task_service.update_status(
            db_conn, user_b["token"], task_a["id"], "Completed",
            reference_date=ref_date, jwt_handler=jwt_handler
        ),
        lambda: task_service.delete_task(db_conn, user_b["token"], task_a["id"], jwt_handler=jwt_handler),
    ):
        with pytest.raises(NotFoundError):
            fn()


def test_flow3_protected_operations_reject_missing_expired_and_tampered_tokens(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    alice = user_factory("int_tok_user", "int_tok_user@uni.edu")
    valid_token = alice["token"]
    header, payload, sig = valid_token.split(".")
    tampered_token = f"{header}.{payload}.{('X' if sig[0] != 'X' else 'Y') + sig[1:]}"

    now = datetime.now(timezone.utc)
    expired_token = jwt.encode(
        {
            "sub": str(alice["user"]["id"]),
            "role": "student",
            "iat": int((now - timedelta(hours=3)).timestamp()),
            "exp": int((now - timedelta(minutes=10)).timestamp()),
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )

    for bad_token in (None, "", expired_token, tampered_token):
        with pytest.raises(AuthenticationError):
            course_service.list_courses(db_conn, bad_token, jwt_handler=jwt_handler)
        with pytest.raises(AuthenticationError):
            task_service.list_tasks(db_conn, bad_token, jwt_handler=jwt_handler)
        with pytest.raises(AuthenticationError):
            scheduler_service.generate_schedule(
                db_conn, bad_token, start_date=ref_date, horizon_days=7, jwt_handler=jwt_handler
            )
        with pytest.raises(AuthenticationError):
            analytics_service.get_student_metrics(
                db_conn, bad_token, reference_date=ref_date, jwt_handler=jwt_handler
            )


def test_flow4_task_priority_calculation_persists_and_retrieves(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    student = user_factory("int_prio_user", "int_prio_user@uni.edu")
    token = student["token"]
    course = course_service.create_course(
        db_conn,
        token,
        course_code="DB-302",
        course_name="Database Systems",
        jwt_handler=jwt_handler,
    )

    due = ref_date + timedelta(days=2)
    expected_score = priority_service.calculate_priority(
        due, importance=5, estimated_effort=6.0, reference_date=ref_date
    )
    created = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="ERD Normalization Project",
        deadline=due,
        importance=5,
        estimated_effort=6.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    assert created["priority_score"] == pytest.approx(expected_score, abs=0.05)

    fetched = task_service.get_task(
        db_conn, token, created["id"], jwt_handler=jwt_handler
    )
    assert fetched["title"] == "ERD Normalization Project"
    assert fetched["importance"] == 5
    assert fetched["estimated_effort"] == pytest.approx(6.0)
    assert fetched["remaining_effort"] == pytest.approx(6.0)
    assert fetched["priority_score"] == pytest.approx(expected_score, abs=0.05)

    row = db_conn.execute(
        "SELECT priority_score FROM tasks WHERE id = ?", (created["id"],)
    ).fetchone()
    assert row is not None
    persisted_score = float(row["priority_score"] if hasattr(row, "keys") else row[0])
    assert persisted_score == pytest.approx(expected_score, abs=0.05)


def test_flow5_dependency_completion_and_reopen_rules_end_to_end(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    student = user_factory("int_dep_user", "int_dep_user@uni.edu")
    token = student["token"]
    course = course_service.create_course(
        db_conn,
        token,
        course_code="OS-303",
        course_name="Operating Systems",
        jwt_handler=jwt_handler,
    )

    prereq = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Read Chapter 4",
        deadline=ref_date + timedelta(days=2),
        importance=3,
        estimated_effort=2.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    dependent = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Solve Scheduling Lab",
        deadline=ref_date + timedelta(days=5),
        importance=4,
        estimated_effort=3.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )

    dependency_service.add_dependency(
        db_conn,
        token,
        task_id=dependent["id"],
        prerequisite_task_id=prereq["id"],
        jwt_handler=jwt_handler,
    )

    # Cannot complete dependent before prerequisite
    with pytest.raises(ConflictError):
        task_service.update_status(
            db_conn, token, dependent["id"], "Completed",
            reference_date=ref_date, jwt_handler=jwt_handler
        )

    # Complete prerequisite then dependent
    task_service.update_status(
        db_conn, token, prereq["id"], "Completed",
        reference_date=ref_date, jwt_handler=jwt_handler
    )
    task_service.update_status(
        db_conn, token, dependent["id"], "Completed",
        reference_date=ref_date, jwt_handler=jwt_handler
    )

    # Cannot reopen prerequisite while dependent remains Completed
    with pytest.raises(ConflictError):
        task_service.update_status(
            db_conn, token, prereq["id"], "Pending",
            reference_date=ref_date, jwt_handler=jwt_handler
        )

    metrics = analytics_service.get_student_metrics(
        db_conn, token, reference_date=ref_date, jwt_handler=jwt_handler
    )
    assert metrics["total_tasks"] == 2
    assert metrics["completed_tasks"] == 2
    assert metrics["completion_percentage"] == pytest.approx(100.0)


def test_flow6_generate_schedule_respects_capacity_prereqs_and_unschedulable(
    db_conn: sqlite3.Connection,
    user_factory,
    jwt_handler: JWTHandler,
    ref_date: date,
) -> None:
    student = user_factory(
        "int_sched_user", "int_sched_user@uni.edu", preferred_session_hours=1.5
    )
    token = student["token"]

    availability = {0: 3.0, 1: 3.0, 2: 2.0, 3: 3.0, 4: 2.0, 5: 1.0, 6: 0.0}
    workload_service.set_availability(
        db_conn, token, availability, jwt_handler=jwt_handler
    )

    course = course_service.create_course(
        db_conn,
        token,
        course_code="AI-401",
        course_name="Artificial Intelligence",
        jwt_handler=jwt_handler,
    )
    t_prereq = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Dataset Prep",
        deadline=ref_date + timedelta(days=3),
        importance=4,
        estimated_effort=2.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    t_dep = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Model Report",
        deadline=ref_date + timedelta(days=4),
        importance=5,
        estimated_effort=2.5,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    t_tight = task_service.create_task(
        db_conn,
        token,
        course_id=course["id"],
        title="Impossible Today Task",
        deadline=ref_date,
        importance=5,
        estimated_effort=5.0,
        reference_date=ref_date,
        jwt_handler=jwt_handler,
    )
    dependency_service.add_dependency(
        db_conn,
        token,
        task_id=t_dep["id"],
        prerequisite_task_id=t_prereq["id"],
        jwt_handler=jwt_handler,
    )

    result = scheduler_service.generate_schedule(
        db_conn,
        token,
        start_date=ref_date,
        horizon_days=7,
        jwt_handler=jwt_handler,
    )
    latest = scheduler_service.get_latest_schedule(
        db_conn, token, jwt_handler=jwt_handler
    )

    assert len(latest["allocations"]) == len(result["allocations"])
    assert latest["total_allocated_hours"] == pytest.approx(
        result["total_allocated_hours"], abs=1e-6
    )

    per_day: dict[str, float] = defaultdict(float)
    per_title: dict[str, float] = defaultdict(float)
    slots_by_title: dict[str, list[tuple[str, int]]] = defaultdict(list)
    effort_by_title = {
        "Dataset Prep": 2.0,
        "Model Report": 2.5,
        "Impossible Today Task": 5.0,
    }

    for block in latest["allocations"]:
        alloc = float(block["allocated_hours"])
        assert 0.0 < alloc <= 1.5 + 1e-6
        study_dt = date.fromisoformat(block["study_date"])
        due_dt = date.fromisoformat(block["task_deadline"])
        assert study_dt <= due_dt
        per_day[block["study_date"]] += alloc
        per_title[block["task_title"]] += alloc
        slots_by_title[block["task_title"]].append(
            (block["study_date"], int(block["session_index"]))
        )

    for day_iso, total_h in per_day.items():
        cap = availability[date.fromisoformat(day_iso).weekday()]
        assert total_h <= cap + 1e-6

    for title, total_h in per_title.items():
        assert total_h <= effort_by_title[title] + 1e-6

    assert slots_by_title["Dataset Prep"] and slots_by_title["Model Report"]
    assert max(slots_by_title["Dataset Prep"]) < min(slots_by_title["Model Report"])

    unsched_titles = {u["task_title"] for u in latest["unschedulable"]}
    assert t_tight["title"] in unsched_titles
    assert latest["total_unscheduled_hours"] >= 2.0 - 1e-6
