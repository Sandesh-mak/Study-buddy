"""Unit tests for U/I/E priority scoring and task ranking (FR-02)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from services import priority_service
from utils.exceptions import ValidationError


def test_normal_priority_breakdown_matches_weighted_formula(ref_date: date) -> None:
    due = ref_date + timedelta(days=3)
    bd = priority_service.calculate_breakdown(
        due, importance=4, estimated_effort=5.0, reference_date=ref_date
    )
    score = priority_service.calculate_priority(
        due, importance=4, estimated_effort=5.0, reference_date=ref_date
    )

    assert 0.0 <= bd["urgency"] <= 100.0
    assert 0.0 <= bd["importance_norm"] <= 100.0
    assert 0.0 <= bd["effort_norm"] <= 100.0
    assert 0.0 <= score <= 100.0

    expected = (
        priority_service.WEIGHT_URGENCY * bd["urgency"]
        + priority_service.WEIGHT_IMPORTANCE * bd["importance_norm"]
        + priority_service.WEIGHT_EFFORT * bd["effort_norm"]
    )
    assert score == pytest.approx(expected, abs=0.05)
    assert bd["priority_score"] == pytest.approx(score, abs=1e-6)


def test_min_and_max_boundaries_and_effort_cap(ref_date: date) -> None:
    low_score = priority_service.calculate_priority(
        ref_date + timedelta(days=60),
        importance=1,
        estimated_effort=0.5,
        reference_date=ref_date,
    )
    high_score = priority_service.calculate_priority(
        ref_date - timedelta(days=5),
        importance=5,
        estimated_effort=priority_service.EFFORT_CAP_HOURS,
        reference_date=ref_date,
    )
    assert 0.0 <= low_score < high_score <= 100.0

    bd_at_cap = priority_service.calculate_breakdown(
        ref_date + timedelta(days=2),
        importance=3,
        estimated_effort=priority_service.EFFORT_CAP_HOURS,
        reference_date=ref_date,
    )
    bd_above_cap = priority_service.calculate_breakdown(
        ref_date + timedelta(days=2),
        importance=3,
        estimated_effort=priority_service.EFFORT_CAP_HOURS + 25.0,
        reference_date=ref_date,
    )
    assert bd_at_cap["effort_norm"] == pytest.approx(bd_above_cap["effort_norm"])


def test_priority_monotonicity_for_urgency_importance_and_effort(ref_date: date) -> None:
    urgent = priority_service.calculate_urgency(ref_date, reference_date=ref_date)
    overdue = priority_service.calculate_urgency(
        ref_date - timedelta(days=2), reference_date=ref_date
    )
    later = priority_service.calculate_urgency(
        ref_date + timedelta(days=14), reference_date=ref_date
    )
    assert overdue >= urgent >= later

    imp_low = priority_service.calculate_priority(
        ref_date + timedelta(days=4), 1, 2.0, reference_date=ref_date
    )
    imp_high = priority_service.calculate_priority(
        ref_date + timedelta(days=4), 5, 2.0, reference_date=ref_date
    )
    assert imp_high > imp_low

    eff_low = priority_service.calculate_priority(
        ref_date + timedelta(days=4), 3, 1.0, reference_date=ref_date
    )
    eff_high = priority_service.calculate_priority(
        ref_date + timedelta(days=4), 3, 10.0, reference_date=ref_date
    )
    assert eff_high > eff_low


@pytest.mark.parametrize("bad_importance", [0, 6, -1, 3.5, True, False])
def test_invalid_importance_raises_validation_error(
    bad_importance: object, ref_date: date
) -> None:
    with pytest.raises(ValidationError):
        priority_service.calculate_priority(
            ref_date + timedelta(days=2),
            bad_importance,  # type: ignore[arg-type]
            2.0,
            reference_date=ref_date,
        )


@pytest.mark.parametrize(
    "bad_effort", [-0.5, -10.0, 0.0, float("nan"), float("inf"), False]
)
def test_invalid_or_negative_effort_raises_validation_error(
    bad_effort: object, ref_date: date
) -> None:
    with pytest.raises(ValidationError):
        priority_service.calculate_priority(
            ref_date + timedelta(days=2),
            3,
            bad_effort,  # type: ignore[arg-type]
            reference_date=ref_date,
        )


def test_invalid_deadline_raises_validation_error(ref_date: date) -> None:
    with pytest.raises(ValidationError):
        priority_service.calculate_priority(
            "invalid-date", 3, 2.0, reference_date=ref_date
        )


def test_rank_tasks_orders_active_desc_and_completed_last(ref_date: date) -> None:
    tasks = [
        {
            "id": 1,
            "deadline": (ref_date + timedelta(days=10)).isoformat(),
            "importance": 1,
            "estimated_effort": 1.0,
            "status": "Pending",
        },
        {
            "id": 2,
            "deadline": ref_date.isoformat(),
            "importance": 5,
            "estimated_effort": 4.0,
            "status": "Completed",
        },
        {
            "id": 3,
            "deadline": (ref_date + timedelta(days=1)).isoformat(),
            "importance": 5,
            "estimated_effort": 6.0,
            "status": "In Progress",
        },
    ]
    ranked = priority_service.rank_tasks(
        tasks, reference_date=ref_date, completed_last=True
    )
    assert [t["id"] for t in ranked] == [3, 1, 2]
    assert ranked[0]["priority_score"] > ranked[1]["priority_score"]
