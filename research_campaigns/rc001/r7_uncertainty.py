from __future__ import annotations

from dataclasses import dataclass
import random
from typing import Iterable


@dataclass(frozen=True)
class ConfidenceInterval:
    estimate: float
    lower: float
    upper: float
    confidence: float
    samples: int
    bootstrap_iterations: int


def mean(values: Iterable[float]) -> float:
    rows = [
        float(value)
        for value in values
    ]

    if not rows:
        raise ValueError(
            "Cannot compute mean of empty sample."
        )

    return sum(rows) / len(rows)


def deterministic_bootstrap_mean_ci(
    values: Iterable[float],
    *,
    confidence: float = 0.95,
    iterations: int = 2000,
    seed: int = 0,
) -> ConfidenceInterval:

    rows = [
        float(value)
        for value in values
    ]

    if not rows:
        raise ValueError(
            "Bootstrap requires at least one value."
        )

    if not 0 < confidence < 1:
        raise ValueError(
            "confidence must be between 0 and 1."
        )

    if iterations <= 0:
        raise ValueError(
            "iterations must be positive."
        )

    rng = random.Random(seed)

    n = len(rows)

    bootstrap_means = []

    for _ in range(iterations):

        sample = [
            rows[
                rng.randrange(n)
            ]
            for _ in range(n)
        ]

        bootstrap_means.append(
            sum(sample) / n
        )

    bootstrap_means.sort()

    alpha = 1.0 - confidence

    low_index = int(
        (alpha / 2.0)
        * (iterations - 1)
    )

    high_index = int(
        (1.0 - alpha / 2.0)
        * (iterations - 1)
    )

    return ConfidenceInterval(
        estimate=mean(rows),
        lower=bootstrap_means[low_index],
        upper=bootstrap_means[high_index],
        confidence=confidence,
        samples=n,
        bootstrap_iterations=iterations,
    )


def paired_differences(
    left: dict[str, float],
    right: dict[str, float],
) -> list[float]:

    cases = sorted(
        set(left) & set(right)
    )

    return [
        float(left[case_id])
        - float(right[case_id])
        for case_id in cases
    ]


def ranking_stability(
    rankings: Iterable[Iterable[str]],
) -> float:

    rows = [
        tuple(ranking)
        for ranking in rankings
    ]

    if not rows:
        raise ValueError(
            "At least one ranking is required."
        )

    reference = rows[0]

    if not reference:
        return 1.0

    stable = sum(
        1
        for ranking in rows
        if ranking == reference
    )

    return stable / len(rows)
