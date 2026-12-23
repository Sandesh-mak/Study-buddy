"""CLI helper to initialize SQLite schema and optionally load demo seed data.

Usage:
    python -m scripts.init_db              # Initializes schema; seeds if ENABLE_DEMO_SEED=true
    python -m scripts.init_db --no-seed    # Initializes empty schema only
    python -m scripts.init_db --seed       # Forces demo seeding (still idempotent)
"""

from __future__ import annotations

import argparse
import sys

from database.connection import database_session
from database.schema import initialize_database, list_tables
from database.seed import seed_demo_data
from utils.config import load_settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize Study Buddy SQLite database.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--seed", action="store_true", help="Load idempotent demo seed dataset.")
    group.add_argument("--no-seed", action="store_true", help="Skip demo seeding.")
    args = parser.parse_args()

    settings = load_settings()
    db_path = settings.resolve_database_path()
    should_seed = True if args.seed else (False if args.no_seed else settings.enable_demo_seed)

    with database_session(db_path) as conn:
        initialize_database(conn)
        tables = list_tables(conn)
        print(f"[OK] Database ready at: {db_path}")
        print(f"[OK] Tables ({len(tables)}): {', '.join(tables)}")

        if should_seed:
            stats = seed_demo_data(conn)
            print(
                "[OK] Demo seed completed — "
                f"users created: {stats['users_created']}, "
                f"courses created: {stats['courses_created']}, "
                f"tasks created: {stats['tasks_created']}, "
                f"dependencies created: {stats['deps_created']}"
            )
        else:
            print("[INFO] Demo seeding skipped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
