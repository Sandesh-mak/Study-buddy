"""SQLite connection factory and transactional context manager."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def get_connection(db_path: str | Path = ":memory:") -> sqlite3.Connection:
    """Open a SQLite connection with Row factory and foreign keys enforced."""
    target = str(db_path)
    if target != ":memory:":
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        target = str(path)

    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def database_session(
    db_path: str | Path = ":memory:",
) -> Iterator[sqlite3.Connection]:
    """Yield a transactional SQLite connection and close it on exit."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
