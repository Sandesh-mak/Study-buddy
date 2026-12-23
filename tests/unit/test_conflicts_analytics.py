"""Unit tests for conflict detection (FR-04) and progress analytics (FR-07)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from services import analytics_service, conflict_service


def _task(
    task_id: int,
    title: str,
    deadline: date,
    effort: float,
    *,
    course_id: int = 1,
    status: str = "Pending",
    remaining: float | None = None,
) -> dict:
    rem = 0.0 if status == "Completed" else (effort if remaining is None else remaining)
    return {
        "id": task_id,
        "course_id": course_id,
        "course_code": "SE-301",
        "title": title,
        "deadline": deadline.isoformat(),
        "importance": 4,
        "estimated_effort": effort,
        "remaining_effort": rem,
        "status": status,
    }


def test_detects_all_four_conflict_categories(ref_date: date) -> None:
    availability = {d: 2.0 for d in range(7)}
    tasks = [
        _task(1, "Cluster 1", ref_date + timedelta(days=1), 2.5),
        _task(2, "Cluster 2", ref_date + timedelta(days=1), 2.5),
        _task(3, "Cluster 3", ref_date + timedelta(days=2), 1.5),
        _task(4, "Huge Prep", ref_date + timedelta(days=1), 8.0),
        _task(5, "Dependent Early", ref_date + timedelta(days=3), 1.0),
        _task(6, "Prereq Late", ref_date + timedelta(days=6), 1.0),
    ]
    dependencies = [
        {
            "task_id": 5,
            "task_title": "Dependent Early",
            "task_deadline": (ref_date + timedelta(days=3)).isoformat(),
            "task_status": "Pending",
            "task_course_code": "SE-301",
            "prerequisite_task_id": 6,
            "prerequisite_title": "Prereq Late",
            "prerequisite_deadline": (ref_date + timedelta(days=6)).isoformat(),
            "prerequisite_status": "Pending",
            "prerequisite_course_code": "SE-301",
        }
    ]

    result = conflict_service.detect_conflicts_from_data(
        tasks, availability, dependencies, reference_date=ref_date, horizon_days=14
    )
    assert len(result["overloaded_days"]) >= 1
    assert len(result["deadline_clusters"]) >= 1
    assert len(result["insufficient_prep_time"]) >= 1
    assert len(result["dependency_conflicts"]) == 1
    expected_total = (
        len(result["overloaded_days"])
        + len(result["deadline_clusters"])
        + len(result["insufficient_prep_time"])
        + len(result["dependency_conflicts"])
    )
    assert result["total_conflicts"] == expected_total


def test_no_conflicts_when_schedule_has_ample_capacity(ref_date: date) -> None:
    availability = {d: 5.0 for d in range(7)}
    tasks = [
        _task(1, "Light 1", ref_date + timedelta(days=3), 2.0),
        _task(2, "Light 2", ref_date + timedelta(days=8), 2.0),
    ]
    result = conflict_service.detect_conflicts_from_data(
        tasks, availability, [], reference_date=ref_date, horizon_days=14
    )
    assert result["total_conflicts"] == 0


def test_analytics_metrics_empty_and_populated(ref_date: date) -> None:
    empty = analytics_service.compute_metrics([], reference_date=ref_date)
    assert empty["total_tasks"] == 0
    assert empty["completed_tasks"] == 0
    assert empty["pending_tasks"] == 0
    assert empty["overdue_tasks"] == 0
    assert empty["remaining_workload_hours"] == pytest.approx(0.0)
    assert empty["completion_percentage"] == pytest.approx(0.0)

    tasks = [
        _task(1, "Done", ref_date - timedelta(days=2), 3.0, status="Completed"),
        _task(2, "Overdue Pending", ref_date - timedelta(days=1), 4.0, status="Pending"),
        _task(3, "Active IP", ref_date + timedelta(days=3), 5.0, status="In Progress", remaining=2.5),
        _task(4, "Future Pending", ref_date + timedelta(days=7), 2.0, status="Pending"),
    ]
    m = analytics_service.compute_metrics(tasks, reference_date=ref_date)
    assert m["total_tasks"] == 4
    assert m["completed_tasks"] == 1
    assert m["pending_tasks"] == 2
    assert m["in_progress_tasks"] == 1
    assert m["incomplete_tasks"] == 3
    assert m["overdue_tasks"] == 1
    assert m["remaining_workload_hours"] == pytest.approx(8.5)
    assert m["completion_percentage"] == pytest.approx(25.0)
