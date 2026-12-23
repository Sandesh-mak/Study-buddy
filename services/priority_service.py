"""Smart weighted priority scoring using Urgency, Importance, and Effort (FR-02)."""

from __future__ import annotations

import math
from datetime import date
from typing import Any

from utils.exceptions import ValidationError
from utils.time_helpers import parse_iso_date, today_local_date

WEIGHT_URGENCY = 0.50
WEIGHT_IMPORTANCE = 0.35
WEIGHT_EFFORT = 0.15
EFFORT_CAP_HOURS = 20.0


def validate_importance(importance: int) -> int:
    """Validate that importance is an integer on the 1-5 scale."""
    if isinstance(importance, bool) or not isinstance(importance, int):
        raise ValidationError("Importance must be an integer between 1 and 5.")
    if not (1 <= importance <= 5):
        raise ValidationError("Importance must be between 1 and 5.")
    return importance


def validate_effort(estimated_effort: float) -> float:
    """Validate that estimated effort is a finite positive number of hours."""
    if isinstance(estimated_effort, bool) or not isinstance(estimated_effort, (int, float)):
        raise ValidationError("Estimated effort must be a positive number of hours.")
    effort = float(estimated_effort)
    if not math.isfinite(effort) or effort <= 0:
        raise ValidationError("Estimated effort must be greater than 0 hours.")
    return effort


def calculate_urgency(
    deadline: str | date, reference_date: date | None = None
) -> float:
    """Map days remaining until deadline to an Urgency score in [0, 100]."""
    due = parse_iso_date(deadline)
    ref = reference_date or today_local_date()
    days_remaining = (due - ref).days

    if days_remaining < 0:
        return 100.0
    if days_remaining == 0:
        return 95.0
    if days_remaining <= 2:
        return 85.0
    if days_remaining <= 5:
        return 65.0
    if days_remaining <= 10:
        return 45.0
    return 20.0


def calculate_breakdown(
    deadline: str | date,
    importance: int,
    estimated_effort: float,
    reference_date: date | None = None,
) -> dict[str, float | int]:
    """Return U, normalized I, normalized E, days remaining, and final score."""
    due = parse_iso_date(deadline)
    ref = reference_date or today_local_date()
    imp = validate_importance(importance)
    eff = validate_effort(estimated_effort)

    urgency = calculate_urgency(due, reference_date=ref)
    importance_norm = (imp / 5.0) * 100.0
    effort_norm = min(eff / EFFORT_CAP_HOURS, 1.0) * 100.0
    score = round(
        (WEIGHT_URGENCY * urgency)
        + (WEIGHT_IMPORTANCE * importance_norm)
        + (WEIGHT_EFFORT * effort_norm),
        2,
    )
    return {
        "days_remaining": (due - ref).days,
        "urgency": round(urgency, 2),
        "importance_norm": round(importance_norm, 2),
        "effort_norm": round(effort_norm, 2),
        "priority_score": score,
    }


def calculate_priority(
    deadline: str | date,
    importance: int,
    estimated_effort: float,
    reference_date: date | None = None,
) -> float:
    """Compute weighted U/I/E priority score (0.00-100.00)."""
    return float(
        calculate_breakdown(
            deadline, importance, estimated_effort, reference_date=reference_date
        )["priority_score"]
    )


def rank_tasks(
    tasks: list[dict[str, Any]],
    reference_date: date | None = None,
    *,
    completed_last: bool = True,
) -> list[dict[str, Any]]:
    """Return copies of tasks enriched with live U/I/E scores and sorted by priority."""
    ref = reference_date or today_local_date()
    enriched: list[dict[str, Any]] = []
    for task in tasks:
        copy = dict(task)
        details = calculate_breakdown(
            copy["deadline"],
            int(copy["importance"]),
            float(copy["estimated_effort"]),
            reference_date=ref,
        )
        copy["days_remaining"] = details["days_remaining"]
        copy["urgency"] = details["urgency"]
        copy["importance_norm"] = details["importance_norm"]
        copy["effort_norm"] = details["effort_norm"]
        copy["priority_score"] = details["priority_score"]
        enriched.append(copy)

    if completed_last:
        enriched.sort(
            key=lambda t: (
                t.get("status") == "Completed",
                -float(t["priority_score"]),
                str(t["deadline"]),
                int(t.get("id", 0)),
            )
        )
    else:
        enriched.sort(
            key=lambda t: (
                -float(t["priority_score"]),
                str(t["deadline"]),
                int(t.get("id", 0)),
            )
        )
    return enriched
