from __future__ import annotations

from dataclasses import dataclass
import math
import statistics
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .contracts import MetricDirection
from .identity import sha256_json


@dataclass(frozen=True, slots=True)
class DescriptiveSummary:
    count: int
    mean: float
    median: float
    minimum: float
    maximum: float
    variance: float
    standard_deviation: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "count": self.count,
            "mean": self.mean,
            "median": self.median,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "variance": self.variance,
            "standard_deviation": self.standard_deviation,
        }


def summarize(values: Iterable[float]) -> DescriptiveSummary:
    items = tuple(float(value) for value in values)

    if not items:
        raise ValidationError(
            "cannot summarize an empty value collection."
        )
    if any(
        value != value
        or value in (float("inf"), float("-inf"))
        for value in items
    ):
        raise ValidationError(
            "summary values must be finite."
        )

    variance = (
        statistics.pvariance(items)
        if len(items) > 1
        else 0.0
    )

    return DescriptiveSummary(
        count=len(items),
        mean=statistics.fmean(items),
        median=statistics.median(items),
        minimum=min(items),
        maximum=max(items),
        variance=variance,
        standard_deviation=math.sqrt(variance),
    )


@dataclass(frozen=True, slots=True)
class TargetMetricSummary:
    target_id: str
    metric_id: str
    direction: MetricDirection
    summary: DescriptiveSummary

    def __post_init__(self) -> None:
        if not isinstance(self.direction, MetricDirection):
            try:
                object.__setattr__(
                    self,
                    "direction",
                    MetricDirection(self.direction),
                )
            except Exception as exc:
                raise ValidationError(
                    "invalid metric direction."
                ) from exc

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j3.0",
            "target_id": self.target_id,
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "summary": self.summary.to_dict(),
        }

    @property
    def summary_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["summary_sha256"] = self.summary_sha256
        return payload
