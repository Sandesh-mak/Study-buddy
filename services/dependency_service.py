"""Prerequisite task dependency management and DFS cycle detection (FR-06, BR-01, BR-02)."""

from __future__ import annotations

import sqlite3
from typing import Any

from auth.authorization import require_role
from auth.jwt_handler import JWTHandler
from repositories import dependency_repo, task_repo
from utils.exceptions import ConflictError, NotFoundError


def has_cycle(
    conn: sqlite3.Connection,
    *,
    user_id: int,
    task_id: int,
    prerequisite_task_id: int,
) -> bool:
    """Return True if adding (task_id depends on prerequisite_task_id) creates a cycle."""
    if task_id == prerequisite_task_id:
        return True

    adjacency: dict[int, list[int]] = {}
    for t_id, p_id in dependency_repo.get_all_edges(conn, user_id=user_id):
        adjacency.setdefault(t_id, []).append(p_id)

    # Iterative DFS from prerequisite_task_id following existing prerequisites
    stack = [prerequisite_task_id]
    visited: set[int] = set()
    while stack:
        current = stack.pop()
        if current == task_id:
            return True
        if current in visited:
            continue
        visited.add(current)
        stack.extend(adjacency.get(current, []))
    return False


def can_complete_task(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> tuple[bool, list[dict[str, Any]]]:
    """Check whether all prerequisites for task_id are marked Completed."""
    incomplete = dependency_repo.get_incomplete_prerequisites(
        conn, user_id=user_id, task_id=task_id
    )
    return len(incomplete) == 0, incomplete


def can_reopen_task(
    conn: sqlite3.Connection, *, user_id: int, task_id: int
) -> tuple[bool, list[dict[str, Any]]]:
    """Check whether any dependent task is already marked Completed (BR-01)."""
    dependents = dependency_repo.get_dependents(
        conn, user_id=user_id, prerequisite_task_id=task_id
    )
    completed_deps = [d for d in dependents if d["status"] == "Completed"]
    return len(completed_deps) == 0, completed_deps


def add_dependency(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    task_id: int,
    prerequisite_task_id: int,
    jwt_handler: JWTHandler | None = None,
) -> dict[str, int]:
    """Validate ownership, self-link, and cycles before linking prerequisite task."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)

    if task_id == prerequisite_task_id:
        raise ConflictError("Self-dependency is not allowed.")

    task = task_repo.get_task(conn, user_id=ctx.user_id, task_id=task_id)
    prereq = task_repo.get_task(
        conn, user_id=ctx.user_id, task_id=prerequisite_task_id
    )
    if task is None or prereq is None:
        raise NotFoundError("Both tasks must exist in your workspace.")

    if has_cycle(
        conn,
        user_id=ctx.user_id,
        task_id=task_id,
        prerequisite_task_id=prerequisite_task_id,
    ):
        raise ConflictError(
            "Circular dependency detected. This link would create a dependency cycle."
        )

    dependency_repo.add_dependency(
        conn,
        user_id=ctx.user_id,
        task_id=task_id,
        prerequisite_task_id=prerequisite_task_id,
    )
    return {"task_id": task_id, "prerequisite_task_id": prerequisite_task_id}


def remove_dependency(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    task_id: int,
    prerequisite_task_id: int,
    jwt_handler: JWTHandler | None = None,
) -> bool:
    """Remove an existing dependency link owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    removed = dependency_repo.remove_dependency(
        conn,
        user_id=ctx.user_id,
        task_id=task_id,
        prerequisite_task_id=prerequisite_task_id,
    )
    if not removed:
        raise NotFoundError("Dependency link not found.")
    return True


def get_prerequisites(
    conn: sqlite3.Connection,
    token: str | None,
    task_id: int,
    *,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """List prerequisites for a student-owned task."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    if task_repo.get_task(conn, user_id=ctx.user_id, task_id=task_id) is None:
        raise NotFoundError("Task not found.")
    return dependency_repo.get_prerequisites(conn, user_id=ctx.user_id, task_id=task_id)


def list_dependencies(
    conn: sqlite3.Connection,
    token: str | None,
    *,
    jwt_handler: JWTHandler | None = None,
) -> list[dict[str, Any]]:
    """List all detailed dependency links owned by the authenticated student."""
    ctx = require_role(conn, token, ["student"], jwt_handler=jwt_handler)
    return dependency_repo.get_detailed_dependencies(conn, user_id=ctx.user_id)
