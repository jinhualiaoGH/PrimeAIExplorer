from __future__ import annotations

from dataclasses import dataclass
import random
import statistics
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _finite_values(values: Iterable[float]) -> tuple[float, ...]:
    items = tuple(float(v) for v in values)
    if not items:
        raise ValidationError("values cannot be empty.")
    if any(
        value != value
        or value in (float("inf"), float("-inf"))
        for value in items
    ):
        raise ValidationError("values must be finite.")
    return items


def _confidence_level(value: float) -> float:
    value = float(value)
    if not (0.0 < value < 1.0):
        raise ValidationError("confidence_level must be between 0 and 1.")
    return value


@dataclass(frozen=True, slots=True)
class ConfidenceInterval:
    confidence_level: float
    lower: float
    upper: float
    method: str

    def __post_init__(self) -> None:
        level = _confidence_level(self.confidence_level)
        if self.lower > self.upper:
            raise ValidationError("confidence interval lower bound exceeds upper bound.")
        if not isinstance(self.method, str) or not self.method.strip():
            raise ValidationError("confidence interval method must be non-empty.")
        object.__setattr__(self, "confidence_level", level)
        object.__setattr__(self, "method", self.method.strip())

    def to_dict(self) -> dict[str, Any]:
        return {
            "confidence_level": self.confidence_level,
            "lower": self.lower,
            "upper": self.upper,
            "method": self.method,
        }


@dataclass(frozen=True, slots=True)
class BootstrapSummary:
    sample_count: int
    resamples: int
    statistic: str
    estimate: float
    standard_error: float
    interval: ConfidenceInterval
    seed: int

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j4.0",
            "sample_count": self.sample_count,
            "resamples": self.resamples,
            "statistic": self.statistic,
            "estimate": self.estimate,
            "standard_error": self.standard_error,
            "interval": self.interval.to_dict(),
            "seed": self.seed,
        }

    @property
    def bootstrap_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["bootstrap_sha256"] = self.bootstrap_sha256
        return payload


def deterministic_seed(*parts: Any) -> int:
    digest = sha256_json({"parts": list(parts)})
    return int(digest[:16], 16)


def _percentile(sorted_values: tuple[float, ...], probability: float) -> float:
    if not sorted_values:
        raise ValidationError("percentile requires values.")
    if probability <= 0:
        return sorted_values[0]
    if probability >= 1:
        return sorted_values[-1]

    position = (len(sorted_values) - 1) * probability
    lower_index = int(position)
    upper_index = min(lower_index + 1, len(sorted_values) - 1)
    fraction = position - lower_index

    return (
        sorted_values[lower_index] * (1.0 - fraction)
        + sorted_values[upper_index] * fraction
    )


def bootstrap_mean(
    values: Iterable[float],
    *,
    resamples: int = 2000,
    confidence_level: float = 0.95,
    seed: int | None = None,
) -> BootstrapSummary:
    # A bootstrap sample is scientifically a multiset.
    # Canonicalize value ordering so logically identical samples
    # produce identical deterministic seeds and bootstrap results.
    items = tuple(
        sorted(
            _finite_values(values)
        )
    )
    level = _confidence_level(confidence_level)

    if isinstance(resamples, bool) or not isinstance(resamples, int) or resamples < 100:
        raise ValidationError("resamples must be an integer >= 100.")

    resolved_seed = (
        int(seed)
        if seed is not None
        else deterministic_seed("bootstrap_mean", items, resamples, level)
    )
    rng = random.Random(resolved_seed)

    n = len(items)
    estimates = []
    for _ in range(resamples):
        sample = [items[rng.randrange(n)] for _ in range(n)]
        estimates.append(statistics.fmean(sample))

    estimates_sorted = tuple(sorted(estimates))
    alpha = 1.0 - level

    interval = ConfidenceInterval(
        confidence_level=level,
        lower=_percentile(estimates_sorted, alpha / 2.0),
        upper=_percentile(estimates_sorted, 1.0 - alpha / 2.0),
        method="percentile_bootstrap",
    )

    standard_error = (
        statistics.pstdev(estimates)
        if len(estimates) > 1
        else 0.0
    )

    return BootstrapSummary(
        sample_count=n,
        resamples=resamples,
        statistic="mean",
        estimate=statistics.fmean(items),
        standard_error=standard_error,
        interval=interval,
        seed=resolved_seed,
    )
