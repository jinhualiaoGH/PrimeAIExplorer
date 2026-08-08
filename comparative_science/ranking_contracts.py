from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .contracts import MetricDirection
from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


class RankingMethod(str, Enum):
    METRIC_VALUE = "metric_value"
    SIGNIFICANCE_AWARE = "significance_aware"


@dataclass(frozen=True, slots=True)
class RankingPolicy:
    method: RankingMethod = RankingMethod.METRIC_VALUE
    significance_alpha: float = 0.05
    require_adjusted_significance: bool = True
    tie_tolerance: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.method, RankingMethod):
            try:
                object.__setattr__(
                    self,
                    "method",
                    RankingMethod(self.method),
                )
            except Exception as exc:
                raise ValidationError("invalid ranking method.") from exc

        alpha = float(self.significance_alpha)
        if not (0.0 < alpha < 1.0):
            raise ValidationError(
                "significance_alpha must be between 0 and 1."
            )
        object.__setattr__(self, "significance_alpha", alpha)

        tolerance = float(self.tie_tolerance)
        if tolerance < 0:
            raise ValidationError("tie_tolerance cannot be negative.")
        object.__setattr__(self, "tie_tolerance", tolerance)

        object.__setattr__(
            self,
            "require_adjusted_significance",
            bool(self.require_adjusted_significance),
        )
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method.value,
            "significance_alpha": self.significance_alpha,
            "require_adjusted_significance": self.require_adjusted_significance,
            "tie_tolerance": self.tie_tolerance,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class MetricRankEntry:
    target_id: str
    metric_id: str
    direction: MetricDirection
    value: float
    rank: int
    tied: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_id", _text("target_id", self.target_id))
        object.__setattr__(self, "metric_id", _text("metric_id", self.metric_id))

        if not isinstance(self.direction, MetricDirection):
            try:
                object.__setattr__(
                    self,
                    "direction",
                    MetricDirection(self.direction),
                )
            except Exception as exc:
                raise ValidationError("invalid metric direction.") from exc

        value = float(self.value)
        if value != value or value in (float("inf"), float("-inf")):
            raise ValidationError("rank value must be finite.")
        object.__setattr__(self, "value", value)

        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank <= 0:
            raise ValidationError("rank must be a positive integer.")

        object.__setattr__(self, "tied", bool(self.tied))

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "value": self.value,
            "rank": self.rank,
            "tied": self.tied,
        }


@dataclass(frozen=True, slots=True)
class MetricRanking:
    metric_id: str
    direction: MetricDirection
    entries: tuple[MetricRankEntry, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "metric_id", _text("metric_id", self.metric_id))

        if not isinstance(self.direction, MetricDirection):
            try:
                object.__setattr__(
                    self,
                    "direction",
                    MetricDirection(self.direction),
                )
            except Exception as exc:
                raise ValidationError("invalid metric direction.") from exc

        entries = tuple(self.entries)
        if not entries:
            raise ValidationError("metric ranking requires entries.")
        if any(not isinstance(item, MetricRankEntry) for item in entries):
            raise ValidationError("entries must contain MetricRankEntry values.")

        target_ids = [item.target_id for item in entries]
        if len(target_ids) != len(set(target_ids)):
            raise ValidationError("metric ranking target IDs must be unique.")

        object.__setattr__(
            self,
            "entries",
            tuple(
                sorted(
                    entries,
                    key=lambda item: (item.rank, item.target_id),
                )
            ),
        )

    @property
    def ranking_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j5.0",
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "entries": [item.to_dict() for item in self.entries],
        }
