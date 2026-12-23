"""Unit tests for heuristic study schedule generation (FR-05, BR-03, BR-04)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

import pytest

from services import scheduler_service
from utils.exceptions import ValidationError


def _task(
    task_id: int,
    title: str,
    deadline: date,
    effort: float,
    *,
    importance: int = 3,
    remaining: float | None = None,
    status: str = "Pending",
    priority_score: float = 60.0,
) -> dict:
    rem = 0.0 if status == "Completed" else (effort if remaining is None else remaining)
    return {
        "id": task_id,
        "course_id": 1,
        "course_code": "SE-301",
        "title": title,
        "deadline": deadline.isoformat(),
        "importance": importance,
        "estimated_effort": effort,
        "remaining_effort": rem,
        "status": status,
        "priority_score": priority_score,
    }


def test_schedule_respects_daily_capacity_and_remaining_effort(ref_date: date) -> None:
    availability = {d: 3.0 for d in range(7)}
    availability[6] = 0.0  # Sunday rest
    tasks = [
        _task(1, "Task A", ref_date + timedelta(days=2), 4.0, remaining=2.5, importance=5),
        _task(2, "Task B", ref_date + timedelta(days=4), 5.0, remaining=5.0, importance=4),
        _task(3, "Task C Done", ref_date + timedelta(days=1), 3.0, status="Completed"),
    ]
    deadlines_by_id = {t["id"]: date.fromisoformat(t["deadline"]) for t in tasks}

    result = scheduler_service.build_heuristic_schedule(
        tasks,
        availability,
        [],
        preferred_session_hours=1.5,
        start_date=ref_date,
        horizon_days=7,
    )

    per_day: dict[str, float] = defaultdict(float)
    per_task: dict[int, float] = defaultdict(float)
    for block in result["allocations"]:
        alloc = float(block["allocated_hours"])
        tid = int(block["task_id"])
        assert 0.0 < alloc <= 1.5 + 1e-6
        per_day[block["study_date"]] += alloc
        per_task[tid] += alloc
        assert date.fromisoformat(block["study_date"]) <= deadlines_by_id[tid]

    for day_iso, total_h in per_day.items():
        cap = availability[date.fromisoformat(day_iso).weekday()]
        assert total_h <= cap + 1e-6

    assert per_task[1] == pytest.approx(2.5, abs=1e-6)
    assert per_task[2] == pytest.approx(5.0, abs=1e-6)
    assert 3 not in per_task
    assert result["unschedulable"] == []


def test_schedule_respects_prerequisite_dependency_order(ref_date: date) -> None:
    availability = {d: 2.0 for d in range(7)}
    tasks = [
        _task(1, "Prereq A", ref_date + timedelta(days=4), 2.0, importance=3),
        _task(2, "Dependent B", ref_date + timedelta(days=4), 2.0, importance=5),
    ]
    # Edge convention: (task_id, prerequisite_task_id)
    result = scheduler_service.build_heuristic_schedule(
        tasks,
        availability,
        [(2, 1)],
        preferred_session_hours=2.0,
        start_date=ref_date,
        horizon_days=7,
    )

    a_slots = [
        (b["study_date"], b["session_index"])
        for b in result["allocations"]
        if b["task_id"] == 1
    ]
    b_slots = [
        (b["study_date"], b["session_index"])
        for b in result["allocations"]
        if b["task_id"] == 2
    ]
    assert a_slots and b_slots
    assert max(a_slots) < min(b_slots)
    assert result["unschedulable"] == []


def test_unschedulable_tasks_are_explicitly_reported(ref_date: date) -> None:
    availability = {d: 2.0 for d in range(7)}
    tasks = [
        _task(1, "Too Heavy Soon", ref_date + timedelta(days=1), 6.0, importance=5),
    ]
    result = scheduler_service.build_heuristic_schedule(
        tasks,
        availability,
        [],
        preferred_session_hours=2.0,
        start_date=ref_date,
        horizon_days=7,
    )

    allocated_total = sum(float(b["allocated_hours"]) for b in result["allocations"])
    assert allocated_total <= 4.0 + 1e-6
    assert len(result["unschedulable"]) == 1
    item = result["unschedulable"][0]
    assert item["task_id"] == 1
    assert float(item["remaining_unscheduled_hours"]) == pytest.approx(
        6.0 - allocated_total, abs=1e-6
    )
    assert item["reason"]


def test_zero_capacity_reports_all_active_tasks_unschedulable(ref_date: date) -> None:
    availability = {d: 0.0 for d in range(7)}
    tasks = [_task(1, "Blocked Task", ref_date + timedelta(days=3), 3.0)]
    result = scheduler_service.build_heuristic_schedule(
        tasks,
        availability,
        [],
        preferred_session_hours=1.5,
        start_date=ref_date,
        horizon_days=7,
    )
    assert result["allocations"] == []
    assert len(result["unschedulable"]) == 1
    assert result["unschedulable"][0]["task_id"] == 1
    assert result["unschedulable"][0]["remaining_unscheduled_hours"] == pytest.approx(3.0)


@pytest.mark.parametrize("bad_horizon", [0, -3, 100])
def test_invalid_horizon_raises_validation_error(bad_horizon: int, ref_date: date) -> None:
    with pytest.raises(ValidationError):
        scheduler_service.build_heuristic_schedule(
            [],
            {d: 2.0 for d in range(7)},
            [],
            start_date=ref_date,
            horizon_days=bad_horizon,
        )
