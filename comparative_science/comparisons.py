from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .contracts import MetricDirection
from .identity import sha256_json


class PairwiseOutcome(str, Enum):
    LEFT_WIN = "left_win"
    TIE = "tie"
    RIGHT_WIN = "right_win"
    DESCRIPTIVE = "descriptive"


@dataclass(frozen=True, slots=True)
class PairwiseMetricComparison:
    left_target_id: str
    right_target_id: str
    metric_id: str
    direction: MetricDirection
    left_mean: float
    right_mean: float
    absolute_difference: float
    relative_difference: float | None
    outcome: PairwiseOutcome

    def __post_init__(self) -> None:
        if self.left_target_id == self.right_target_id:
            raise ValidationError(
                "pairwise comparison requires distinct targets."
            )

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

        if not isinstance(self.outcome, PairwiseOutcome):
            try:
                object.__setattr__(
                    self,
                    "outcome",
                    PairwiseOutcome(self.outcome),
                )
            except Exception as exc:
                raise ValidationError(
                    "invalid pairwise outcome."
                ) from exc

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j3.0",
            "left_target_id": self.left_target_id,
            "right_target_id": self.right_target_id,
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "left_mean": self.left_mean,
            "right_mean": self.right_mean,
            "absolute_difference": self.absolute_difference,
            "relative_difference": self.relative_difference,
            "outcome": self.outcome.value,
        }

    @property
    def comparison_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["comparison_sha256"] = self.comparison_sha256
        return payload


def compare_means(
    *,
    left_target_id: str,
    right_target_id: str,
    metric_id: str,
    direction: MetricDirection,
    left_mean: float,
    right_mean: float,
    tie_tolerance: float = 0.0,
) -> PairwiseMetricComparison:
    if tie_tolerance < 0:
        raise ValidationError(
            "tie_tolerance cannot be negative."
        )

    difference = left_mean - right_mean
    absolute_difference = abs(difference)

    relative_difference = (
        None
        if right_mean == 0
        else difference / abs(right_mean)
    )

    if direction == MetricDirection.DESCRIPTIVE:
        outcome = PairwiseOutcome.DESCRIPTIVE
    elif absolute_difference <= tie_tolerance:
        outcome = PairwiseOutcome.TIE
    elif direction == MetricDirection.HIGHER_IS_BETTER:
        outcome = (
            PairwiseOutcome.LEFT_WIN
            if left_mean > right_mean
            else PairwiseOutcome.RIGHT_WIN
        )
    elif direction == MetricDirection.LOWER_IS_BETTER:
        outcome = (
            PairwiseOutcome.LEFT_WIN
            if left_mean < right_mean
            else PairwiseOutcome.RIGHT_WIN
        )
    else:
        raise ValidationError(
            "unsupported metric direction."
        )

    return PairwiseMetricComparison(
        left_target_id=left_target_id,
        right_target_id=right_target_id,
        metric_id=metric_id,
        direction=direction,
        left_mean=float(left_mean),
        right_mean=float(right_mean),
        absolute_difference=float(absolute_difference),
        relative_difference=(
            None
            if relative_difference is None
            else float(relative_difference)
        ),
        outcome=outcome,
    )
