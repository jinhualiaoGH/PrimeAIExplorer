import pytest

from research_campaigns.rc001.r7_uncertainty import (
    deterministic_bootstrap_mean_ci,
    mean,
    paired_differences,
    ranking_stability,
)


def test_mean():
    assert mean(
        [0.0, 1.0, 1.0]
    ) == pytest.approx(
        2 / 3
    )


def test_mean_rejects_empty_sample():
    with pytest.raises(
        ValueError,
        match="empty sample",
    ):
        mean([])


def test_bootstrap_is_deterministic():
    values = [
        0.0,
        1.0,
        1.0,
        0.0,
        1.0,
    ]

    a = deterministic_bootstrap_mean_ci(
        values,
        seed=42,
        iterations=500,
    )

    b = deterministic_bootstrap_mean_ci(
        values,
        seed=42,
        iterations=500,
    )

    assert a == b


def test_bootstrap_contains_estimate():
    result = deterministic_bootstrap_mean_ci(
        [0.0, 1.0, 1.0],
        seed=7,
        iterations=500,
    )

    assert result.lower <= result.estimate
    assert result.estimate <= result.upper


def test_invalid_confidence_rejected():
    with pytest.raises(ValueError):
        deterministic_bootstrap_mean_ci(
            [1.0],
            confidence=1.0,
        )


def test_invalid_iterations_rejected():
    with pytest.raises(ValueError):
        deterministic_bootstrap_mean_ci(
            [1.0],
            iterations=0,
        )


def test_paired_differences():
    left = {
        "C1": 1.0,
        "C2": 0.0,
        "C3": 1.0,
    }

    right = {
        "C1": 0.0,
        "C2": 0.0,
        "C4": 1.0,
    }

    assert paired_differences(
        left,
        right,
    ) == [
        1.0,
        0.0,
    ]


def test_ranking_stability():
    result = ranking_stability(
        [
            ["B001", "B002"],
            ["B001", "B002"],
            ["B002", "B001"],
            ["B001", "B002"],
        ]
    )

    assert result == 0.75


def test_empty_ranking_collection_rejected():
    with pytest.raises(ValueError):
        ranking_stability([])
