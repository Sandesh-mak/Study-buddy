"""Idempotent realistic demonstration dataset seeder for Study Buddy.

Creates:
- 1 demo Administrator account (aggregate stats / account oversight only).
- 2 demo Student accounts:
    * sandesh_demo: 6 distinct courses, 8-12 randomized tasks per course.
    * aiman_demo:   7 distinct courses, 8-12 randomized tasks per course.
  Each student receives realistic weekday study availability, preferred study
  session length, valid acyclic prerequisite chains, and realistic overdue/
  clustered/conflict scenarios so every dashboard feature is demonstrable.

Passwords are read from environment variables (DEMO_ADMIN_PASSWORD,
DEMO_STUDENT1_PASSWORD, DEMO_STUDENT2_PASSWORD) and hashed with bcrypt.
Plaintext passwords are never hardcoded in Python source files or stored in SQLite.
"""

from __future__ import annotations

import os
import random
import sqlite3
from datetime import date, timedelta
from typing import Callable

from repositories import (
    availability_repo,
    course_repo,
    dependency_repo,
    task_repo,
    user_repo,
)
from utils.exceptions import ConfigurationError
from utils.time_helpers import format_iso_date, today_local_date

STUDENT_1_COURSES: list[tuple[str, str]] = [
    ("SE-301", "Software Engineering"),
    ("DB-302", "Database Systems"),
    ("OS-303", "Operating Systems"),
    ("CN-304", "Computer Networks"),
    ("CC-305", "Compiler Construction"),
    ("WE-306", "Web Engineering"),
]

STUDENT_2_COURSES: list[tuple[str, str]] = [
    ("DS-201", "Data Structures and Algorithms"),
    ("DM-202", "Discrete Mathematics"),
    ("LA-203", "Linear Algebra"),
    ("AI-204", "Introduction to Artificial Intelligence"),
    ("HCI-205", "Human-Computer Interaction"),
    ("CA-206", "Computer Architecture"),
    ("TW-207", "Technical and Academic Writing"),
]

TASK_TEMPLATES: list[str] = [
    "Lecture Reading Summary",
    "Weekly Lab Sheet",
    "Practice Quiz Prep",
    "Written Assignment",
    "Design Diagram Draft",
    "Case Study Analysis",
    "Problem Set",
    "Midterm Revision Notes",
    "Group Presentation Slides",
    "Code Walkthrough Report",
    "Viva Preparation Sheet",
    "Final Project Milestone",
]


def _default_bcrypt_hasher(plain_password: str) -> str:
    """Hash a password using salted bcrypt."""
    try:
        import bcrypt
    except ImportError as exc:
        raise ImportError(
            "bcrypt is required to seed passwords securely. "
            "Install dependencies via: pip install -r requirements.txt"
        ) from exc
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _compute_initial_priority(
    deadline: date, importance: int, estimated_effort: float, ref_date: date
) -> float:
    """Compute U/I/E priority score matching SRS v1.1 Section 4.2."""
    days_remaining = (deadline - ref_date).days
    if days_remaining < 0:
        urgency = 100.0
    elif days_remaining == 0:
        urgency = 95.0
    elif days_remaining <= 2:
        urgency = 85.0
    elif days_remaining <= 5:
        urgency = 65.0
    elif days_remaining <= 10:
        urgency = 45.0
    else:
        urgency = 20.0

    importance_norm = (importance / 5.0) * 100.0
    effort_norm = min(estimated_effort / 20.0, 1.0) * 100.0
    return round((0.50 * urgency) + (0.35 * importance_norm) + (0.15 * effort_norm), 2)


def _load_demo_passwords() -> tuple[str, str, str]:
    """Read local-only demo account passwords from environment variables."""
    admin_pw = os.getenv("DEMO_ADMIN_PASSWORD", "").strip()
    s1_pw = os.getenv("DEMO_STUDENT1_PASSWORD", "").strip()
    s2_pw = os.getenv("DEMO_STUDENT2_PASSWORD", "").strip()
    if not admin_pw or not s1_pw or not s2_pw:
        raise ConfigurationError(
            "Demo seed passwords are missing. Copy .env.example to .env "
            "(or define DEMO_ADMIN_PASSWORD, DEMO_STUDENT1_PASSWORD, "
            "and DEMO_STUDENT2_PASSWORD in your environment) before seeding."
        )
    return admin_pw, s1_pw, s2_pw


def _seed_student_workspace(
    conn: sqlite3.Connection,
    *,
    username: str,
    email: str,
    password: str,
    preferred_session_hours: float,
    courses: list[tuple[str, str]],
    weekly_hours: dict[int, float],
    rng_seed: int,
    ref_date: date,
    hasher: Callable[[str], str],
) -> dict[str, int]:
    """Seed one student account if missing; return stats for reporting."""
    if user_repo.exists_username_or_email(conn, username, email):
        return {"users_created": 0, "courses_created": 0, "tasks_created": 0, "deps_created": 0}

    rng = random.Random(rng_seed)
    user = user_repo.create_user(
        conn,
        username=username,
        email=email,
        password_hash=hasher(password),
        role="student",
        preferred_session_hours=preferred_session_hours,
        is_active=1,
    )
    user_id = int(user["id"])
    availability_repo.set_weekly_availability(conn, user_id=user_id, hours_by_day=weekly_hours)

    courses_created = 0
    tasks_created = 0
    deps_created = 0

    for c_idx, (code, name) in enumerate(courses):
        course = course_repo.create_course(
            conn, user_id=user_id, course_code=code, course_name=name
        )
        course_id = int(course["id"])
        courses_created += 1

        task_count = rng.randint(8, 12)
        templates = TASK_TEMPLATES.copy()
        rng.shuffle(templates)

        created_tasks: list[dict] = []

        for t_idx in range(task_count):
            label = f"{code} {templates[t_idx]}"
            effort = float(rng.choice([1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0]))
            importance = rng.randint(1, 5)

            if t_idx == 0:
                due_date = ref_date - timedelta(days=rng.randint(2, 6))
                status = "Completed"
                remaining = 0.0
            elif t_idx == 1:
                due_date = ref_date - timedelta(days=rng.randint(1, 3))
                status = "Completed"
                remaining = 0.0
            elif c_idx == 0 and t_idx == 2:
                due_date = ref_date - timedelta(days=2)
                status = "Pending"
                remaining = effort
            elif c_idx in (0, 1) and t_idx == 3:
                due_date = ref_date + timedelta(days=1)
                status = "In Progress"
                remaining = round(effort * 0.5, 2)
            elif t_idx == 4:
                due_date = ref_date + timedelta(days=rng.randint(0, 4))
                status = rng.choice(["Pending", "In Progress"])
                remaining = effort if status == "Pending" else round(effort * 0.5, 2)
            else:
                due_date = ref_date + timedelta(days=rng.randint(3, 24))
                status = rng.choices(["Pending", "In Progress"], weights=[0.7, 0.3])[0]
                remaining = effort if status == "Pending" else round(effort * 0.5, 2)

            priority_score = _compute_initial_priority(due_date, importance, effort, ref_date)
            task = task_repo.create_task(
                conn,
                user_id=user_id,
                course_id=course_id,
                title=label,
                deadline=format_iso_date(due_date),
                importance=importance,
                estimated_effort=effort,
                remaining_effort=remaining,
                status=status,
                priority_score=priority_score,
            )
            created_tasks.append(task)
            tasks_created += 1

        if len(created_tasks) >= 2:
            dependency_repo.add_dependency(
                conn,
                user_id=user_id,
                task_id=int(created_tasks[1]["id"]),
                prerequisite_task_id=int(created_tasks[0]["id"]),
            )
            deps_created += 1

        if len(created_tasks) >= 6:
            dependency_repo.add_dependency(
                conn,
                user_id=user_id,
                task_id=int(created_tasks[5]["id"]),
                prerequisite_task_id=int(created_tasks[4]["id"]),
            )
            deps_created += 1

        if c_idx == 0 and len(created_tasks) >= 8:
            dep_task = created_tasks[3]
            late_prereq = created_tasks[7]
            later_due = ref_date + timedelta(days=12)
            late_priority = _compute_initial_priority(
                later_due,
                int(late_prereq["importance"]),
                float(late_prereq["estimated_effort"]),
                ref_date,
            )
            task_repo.update_task(
                conn,
                user_id=user_id,
                task_id=int(late_prereq["id"]),
                course_id=course_id,
                title=late_prereq["title"],
                deadline=format_iso_date(later_due),
                importance=int(late_prereq["importance"]),
                estimated_effort=float(late_prereq["estimated_effort"]),
                remaining_effort=float(late_prereq["remaining_effort"]),
                status="Pending",
                priority_score=late_priority,
            )
            dependency_repo.add_dependency(
                conn,
                user_id=user_id,
                task_id=int(dep_task["id"]),
                prerequisite_task_id=int(late_prereq["id"]),
            )
            deps_created += 1

    return {
        "users_created": 1,
        "courses_created": courses_created,
        "tasks_created": tasks_created,
        "deps_created": deps_created,
    }


def seed_demo_data(
    conn: sqlite3.Connection,
    *,
    reference_date: date | None = None,
    passwords: tuple[str, str, str] | None = None,
    password_hasher: Callable[[str], str] | None = None,
) -> dict[str, int]:
    """Idempotently populate demo Admin + 2 demo Student accounts with sample data."""
    ref_date = reference_date or today_local_date()
    admin_pw, s1_pw, s2_pw = passwords if passwords is not None else _load_demo_passwords()
    hasher = password_hasher or _default_bcrypt_hasher

    totals = {
        "users_created": 0,
        "courses_created": 0,
        "tasks_created": 0,
        "deps_created": 0,
    }

    if not user_repo.exists_username_or_email(conn, "admin", "admin@studybuddy.local"):
        user_repo.create_user(
            conn,
            username="admin",
            email="admin@studybuddy.local",
            password_hash=hasher(admin_pw),
            role="admin",
            preferred_session_hours=1.5,
            is_active=1,
        )
        totals["users_created"] += 1

    s1_stats = _seed_student_workspace(
        conn,
        username="sandesh_demo",
        email="sandesh.demo@studybuddy.local",
        password=s1_pw,
        preferred_session_hours=1.5,
        courses=STUDENT_1_COURSES,
        weekly_hours={0: 3.5, 1: 3.5, 2: 3.5, 3: 3.5, 4: 2.5, 5: 5.0, 6: 4.0},
        rng_seed=42,
        ref_date=ref_date,
        hasher=hasher,
    )

    s2_stats = _seed_student_workspace(
        conn,
        username="aiman_demo",
        email="aiman.demo@studybuddy.local",
        password=s2_pw,
        preferred_session_hours=2.0,
        courses=STUDENT_2_COURSES,
        weekly_hours={0: 3.0, 1: 3.0, 2: 3.0, 3: 3.0, 4: 2.0, 5: 4.5, 6: 2.0},
        rng_seed=99,
        ref_date=ref_date,
        hasher=hasher,
    )

    for key in totals:
        totals[key] += s1_stats[key] + s2_stats[key]
    return totals
