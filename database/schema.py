"""Idempotent SQLite schema definition aligned with SDS v1.0 Section 3."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from database.connection import database_session

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    preferred_session_hours REAL NOT NULL DEFAULT 1.5
        CHECK (preferred_session_hours BETWEEN 0.5 AND 3.0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    course_code TEXT NOT NULL,
    course_name TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, course_code),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    deadline TEXT NOT NULL,
    importance INTEGER NOT NULL CHECK (importance BETWEEN 1 AND 5),
    estimated_effort REAL NOT NULL CHECK (estimated_effort > 0),
    remaining_effort REAL NOT NULL CHECK (remaining_effort >= 0),
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'In Progress', 'Completed')),
    priority_score REAL NOT NULL DEFAULT 0.0
        CHECK (priority_score BETWEEN 0 AND 100),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (remaining_effort <= estimated_effort),
    UNIQUE (id, user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id, user_id) REFERENCES courses(id, user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS task_dependencies (
    task_id INTEGER NOT NULL,
    prerequisite_task_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (task_id, prerequisite_task_id),
    CHECK (task_id != prerequisite_task_id),
    FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_task_id, user_id) REFERENCES tasks(id, user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    available_hours REAL NOT NULL CHECK (available_hours BETWEEN 0 AND 24),
    UNIQUE (user_id, day_of_week),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schedule_allocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    study_date TEXT NOT NULL,
    session_index INTEGER NOT NULL CHECK (session_index >= 1),
    allocated_hours REAL NOT NULL CHECK (allocated_hours > 0),
    generated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schedule_unschedulable (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    task_id INTEGER NOT NULL,
    remaining_unscheduled_hours REAL NOT NULL CHECK (remaining_unscheduled_hours > 0),
    reason TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (task_id, user_id) REFERENCES tasks(id, user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_courses_user ON courses(user_id);
CREATE INDEX IF NOT EXISTS idx_tasks_user_status ON tasks(user_id, status);
CREATE INDEX IF NOT EXISTS idx_tasks_user_deadline ON tasks(user_id, deadline);
CREATE INDEX IF NOT EXISTS idx_tasks_course ON tasks(course_id);
CREATE INDEX IF NOT EXISTS idx_deps_prereq ON task_dependencies(prerequisite_task_id);
CREATE INDEX IF NOT EXISTS idx_sched_user_date ON schedule_allocations(user_id, study_date);
CREATE INDEX IF NOT EXISTS idx_unsched_user ON schedule_unschedulable(user_id);
"""


def initialize_database(conn: sqlite3.Connection) -> None:
    """Create all tables and indexes idempotently on the given connection."""
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_SQL)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def initialize_database_file(db_path: str | Path) -> None:
    """Create/upgrade schema on a file-backed SQLite database."""
    with database_session(db_path) as conn:
        initialize_database(conn)


def list_tables(conn: sqlite3.Connection) -> list[str]:
    """Return user-defined table names (excluding SQLite internal tables)."""
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name ASC
        """
    ).fetchall()
    return [row["name"] for row in rows]
