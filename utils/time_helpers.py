"""UTC timestamp and ISO-8601 date utilities."""

from __future__ import annotations

from datetime import date, datetime, timezone

from utils.exceptions import ValidationError

DAY_NAMES: dict[int, str] = {
    0: "Monday",
    1: "Tuesday",
    2: "Wednesday",
    3: "Thursday",
    4: "Friday",
    5: "Saturday",
    6: "Sunday",
}


def utc_now_iso() -> str:
    """Return the current UTC timestamp formatted as YYYY-MM-DDTHH:MM:SSZ."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today_local_date() -> date:
    """Return the current local calendar date."""
    return date.today()


def format_iso_date(value: date) -> str:
    """Format a datetime.date as YYYY-MM-DD."""
    if not isinstance(value, date):
        raise ValidationError("Expected a valid calendar date.")
    return value.isoformat()


def parse_iso_date(value: str | date) -> date:
    """Parse an ISO-8601 YYYY-MM-DD string (or pass through a date object)."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValidationError("Deadline must be provided as YYYY-MM-DD.")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValidationError(
            f"Invalid date format '{value}'. Expected YYYY-MM-DD."
        ) from exc
