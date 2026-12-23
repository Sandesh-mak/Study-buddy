"""Environment-driven application configuration loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from utils.exceptions import ConfigurationError

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - allows stdlib-only DB inspection
    load_dotenv = None

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable configuration snapshot loaded from environment variables."""

    app_name: str
    app_env: str
    database_path: str
    test_database_path: str
    jwt_secret: str | None
    jwt_algorithm: str
    jwt_expiry_minutes: int
    enable_demo_seed: bool

    def resolve_database_path(self, override_path: str | None = None) -> str:
        """Resolve a relative database path against the project root."""
        raw = override_path if override_path is not None else self.database_path
        if raw == ":memory:":
            return raw
        path = Path(raw)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return str(path)

    def require_jwt_secret(self) -> str:
        """Return configured JWT_SECRET or raise ConfigurationError if absent/weak."""
        if not self.jwt_secret or not self.jwt_secret.strip():
            raise ConfigurationError(
                "JWT_SECRET is not set. Define JWT_SECRET in your .env file "
                "or CI workflow environment."
            )
        return self.jwt_secret


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Load environment variables (optionally reading a .env file first)."""
    if load_dotenv is not None:
        target = Path(env_file) if env_file else PROJECT_ROOT / ".env"
        if target.exists():
            load_dotenv(dotenv_path=target, override=False)

    expiry_raw = os.getenv("JWT_EXPIRY_MINUTES", "60")
    try:
        expiry_minutes = int(expiry_raw)
        if expiry_minutes <= 0:
            raise ValueError
    except ValueError as exc:
        raise ConfigurationError(
            "JWT_EXPIRY_MINUTES must be a positive integer."
        ) from exc

    return Settings(
        app_name=os.getenv("APP_NAME", "Study Buddy"),
        app_env=os.getenv("APP_ENV", "development"),
        database_path=os.getenv("DATABASE_PATH", "database/data/study_buddy.db"),
        test_database_path=os.getenv("TEST_DATABASE_PATH", ":memory:"),
        jwt_secret=os.getenv("JWT_SECRET"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        jwt_expiry_minutes=expiry_minutes,
        enable_demo_seed=_parse_bool(os.getenv("ENABLE_DEMO_SEED"), default=False),
    )
