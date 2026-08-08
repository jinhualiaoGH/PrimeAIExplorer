from __future__ import annotations

from dataclasses import dataclass
import math
import statistics
from typing import Any, Iterable, Sequence

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _values(values: Iterable[float]) -> tuple[float, ...]:
    items = tuple(float(v) for v in values)
    if not items:
        raise ValidationError("hypothesis-test values cannot be empty.")
    if any(
        value != value
        or value in (float("inf"), float("-inf"))
        for value in items
    ):
        raise ValidationError("hypothesis-test values must be finite.")
    return items


def _normal_two_sided_p(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2.0))


@dataclass(frozen=True, slots=True)
class HypothesisTestResult:
    test_name: str
    statistic: float
    p_value: float
    alpha: float
    reject_null: bool

    def __post_init__(self) -> None:
        if not isinstance(self.test_name, str) or not self.test_name.strip():
            raise ValidationError("test_name must be non-empty.")
        if not (0.0 <= self.p_value <= 1.0):
            raise ValidationError("p_value must be between 0 and 1.")
        if not (0.0 < self.alpha < 1.0):
            raise ValidationError("alpha must be between 0 and 1.")
        object.__setattr__(self, "test_name", self.test_name.strip())

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j4.0",
            "test_name": self.test_name,
            "statistic": self.statistic,
            "p_value": self.p_value,
            "alpha": self.alpha,
            "reject_null": self.reject_null,
        }

    @property
    def test_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["test_sha256"] = self.test_sha256
        return payload


def welch_z_approximation(
    left: Iterable[float],
    right: Iterable[float],
    *,
    alpha: float = 0.05,
) -> HypothesisTestResult:
    a = _values(left)
    b = _values(right)

    if len(a) < 2 or len(b) < 2:
        raise ValidationError(
            "Welch approximation requires at least two values per group."
        )
    if not (0.0 < alpha < 1.0):
        raise ValidationError("alpha must be between 0 and 1.")

    mean_a = statistics.fmean(a)
    mean_b = statistics.fmean(b)
    var_a = statistics.variance(a)
    var_b = statistics.variance(b)

    standard_error = math.sqrt(
        var_a / len(a) + var_b / len(b)
    )

    if standard_error == 0:
        statistic = 0.0 if mean_a == mean_b else math.copysign(float("inf"), mean_a - mean_b)
        p_value = 1.0 if mean_a == mean_b else 0.0
    else:
        statistic = (mean_a - mean_b) / standard_error
        p_value = _normal_two_sided_p(statistic)

    return HypothesisTestResult(
        test_name="welch_normal_approximation",
        statistic=float(statistic),
        p_value=float(p_value),
        alpha=float(alpha),
        reject_null=(p_value < alpha),
    )


def paired_z_approximation(
    left: Iterable[float],
    right: Iterable[float],
    *,
    alpha: float = 0.05,
) -> HypothesisTestResult:
    a = _values(left)
    b = _values(right)

    if len(a) != len(b):
        raise ValidationError(
            "paired approximation requires equal-length samples."
        )
    if len(a) < 2:
        raise ValidationError(
            "paired approximation requires at least two pairs."
        )
    if not (0.0 < alpha < 1.0):
        raise ValidationError("alpha must be between 0 and 1.")

    diffs = tuple(x - y for x, y in zip(a, b))
    mean_diff = statistics.fmean(diffs)
    sd_diff = statistics.stdev(diffs)
    standard_error = sd_diff / math.sqrt(len(diffs))

    if standard_error == 0:
        statistic = 0.0 if mean_diff == 0 else math.copysign(float("inf"), mean_diff)
        p_value = 1.0 if mean_diff == 0 else 0.0
    else:
        statistic = mean_diff / standard_error
        p_value = _normal_two_sided_p(statistic)

    return HypothesisTestResult(
        test_name="paired_normal_approximation",
        statistic=float(statistic),
        p_value=float(p_value),
        alpha=float(alpha),
        reject_null=(p_value < alpha),
    )


def holm_bonferroni(
    p_values: Sequence[float],
) -> tuple[float, ...]:
    values = tuple(float(v) for v in p_values)
    if any(not (0.0 <= value <= 1.0) for value in values):
        raise ValidationError(
            "p-values must be between 0 and 1."
        )

    m = len(values)
    if m == 0:
        return ()

    indexed = sorted(
        enumerate(values),
        key=lambda item: item[1],
    )

    adjusted_sorted: list[tuple[int, float]] = []
    running = 0.0

    for rank, (index, p_value) in enumerate(indexed):
        adjusted = min(
            1.0,
            (m - rank) * p_value,
        )
        running = max(running, adjusted)
        adjusted_sorted.append(
            (index, running)
        )

    result = [0.0] * m
    for index, adjusted in adjusted_sorted:
        result[index] = adjusted
    return tuple(result)
