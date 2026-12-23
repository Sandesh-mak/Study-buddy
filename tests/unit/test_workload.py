"""Unit tests for daily and weekly workload analysis (FR-03)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from services import workload_service
from utils.exceptions import ValidationError


def _task(
    task_id: int,
    deadline: date,
    effort: float,
    status: str = "Pending",
) -> dict:
    return {
        "id": task_id,
        "title": f"Task {task_id}",
        "deadline": deadline.isoformat(),
        "estimated_effort": effort,
        "remaining_effort": 0.0 if status == "Completed" else effort,
        "status": status,
    }


def test_day_load_sums_only_incomplete_tasks_due_that_day(ref_date: date) -> None:
    tasks = [
        _task(1, ref_date, 2.0, "Pending"),
        _task(2, ref_date, 1.5, "In Progress"),
        _task(3, ref_date, 4.0, "Completed"),
        _task(4, ref_date + timedelta(days=1), 3.0, "Pending"),
    ]
    load = workload_service.compute_day_load(
        ref_date, tasks, available_hours=4.0, mode="due"
    )
    assert load["due_task_count"] == 2
    assert load["due_hours"] == pytest.approx(3.5)
    assert load["planned_hours"] == pytest.approx(3.5)
    assert load["is_overloaded"] is False
    assert load["excess_hours"] == pytest.approx(0.0)


def test_day_load_flags_capacity_exceeded(ref_date: date) -> None:
    tasks = [_task(1, ref_date, 2.5), _task(2, ref_date, 2.5)]
    load = workload_service.compute_day_load(
        ref_date, tasks, available_hours=3.0, mode="due"
    )
    assert load["due_hours"] == pytest.approx(5.0)
    assert load["is_overloaded"] is True
    assert load["excess_hours"] == pytest.approx(2.0)


def test_day_load_empty_task_list(ref_date: date) -> None:
    load = workload_service.compute_day_load(
        ref_date, [], available_hours=3.0, mode="due"
    )
    assert load["due_task_count"] == 0
    assert load["due_hours"] == pytest.approx(0.0)
    assert load["is_overloaded"] is False
    assert load["excess_hours"] == pytest.approx(0.0)


def test_day_load_zero_available_hours(ref_date: date) -> None:
    idle = workload_service.compute_day_load(
        ref_date, [], available_hours=0.0, mode="due"
    )
    assert idle["is_overloaded"] is False
    assert idle["excess_hours"] == pytest.approx(0.0)

    busy = workload_service.compute_day_load(
        ref_date, [_task(1, ref_date, 2.0)], available_hours=0.0, mode="due"
    )
    assert busy["is_overloaded"] is True
    assert busy["excess_hours"] == pytest.approx(2.0)


def test_day_load_scheduled_mode(ref_date: date) -> None:
    load = workload_service.compute_day_load(
        ref_date, [], available_hours=2.0, scheduled_hours=3.5, mode="scheduled"
    )
    assert load["planned_hours"] == pytest.approx(3.5)
    assert load["is_overloaded"] is True
    assert load["excess_hours"] == pytest.approx(1.5)


def test_week_load_totals_and_overloaded_days(ref_date: date) -> None:
    availability = {d: 3.0 for d in range(7)}
    availability[6] = 0.0  # Sunday rest
    tasks = [
        _task(1, ref_date, 4.5),                      # Overloaded (4.5 > 3.0)
        _task(2, ref_date + timedelta(days=2), 2.0),  # OK (2.0 <= 3.0)
        _task(3, ref_date + timedelta(days=6), 1.0),  # Overloaded (1.0 > 0.0)
    ]
    week = workload_service.compute_week_load(
        ref_date, tasks, availability, mode="due"
    )
    assert len(week["days"]) == 7
    assert week["total_planned_hours"] == pytest.approx(7.5)
    assert week["total_available_hours"] == pytest.approx(18.0)
    assert week["is_week_overloaded"] is True
    assert len(week["overloaded_days"]) == 2


@pytest.mark.parametrize("bad_hours", [-1.0, 24.5, float("nan"), True])
def test_validate_available_hours_rejects_invalid(bad_hours: object) -> None:
    with pytest.raises(ValidationError):
        workload_service.validate_available_hours(bad_hours)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_session", [0.0, -0.5, 4.0, float("inf")])
def test_validate_session_hours_rejects_invalid(bad_session: object) -> None:
    with pytest.raises(ValidationError):
        workload_service.validate_session_hours(bad_session)  # type: ignore[arg-type]


def test_invalid_mode_raises_validation_error(ref_date: date) -> None:
    with pytest.raises(ValidationError):
        workload_service.compute_day_load(
            ref_date, [], available_hours=3.0, mode="invalid"
        )
