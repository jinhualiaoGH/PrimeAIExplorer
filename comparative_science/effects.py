from __future__ import annotations

from dataclasses import dataclass
import math
import statistics
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _values(values: Iterable[float]) -> tuple[float, ...]:
    items = tuple(float(v) for v in values)
    if not items:
        raise ValidationError("effect-size values cannot be empty.")
    if any(
        value != value
        or value in (float("inf"), float("-inf"))
        for value in items
    ):
        raise ValidationError("effect-size values must be finite.")
    return items


@dataclass(frozen=True, slots=True)
class EffectSize:
    method: str
    value: float
    magnitude: str

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j4.0",
            "method": self.method,
            "value": self.value,
            "magnitude": self.magnitude,
        }

    @property
    def effect_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["effect_sha256"] = self.effect_sha256
        return payload


def classify_standardized_effect(value: float) -> str:
    magnitude = abs(float(value))
    if magnitude < 0.2:
        return "negligible"
    if magnitude < 0.5:
        return "small"
    if magnitude < 0.8:
        return "medium"
    return "large"


def cohens_d(
    left: Iterable[float],
    right: Iterable[float],
) -> EffectSize:
    a = _values(left)
    b = _values(right)

    if len(a) < 2 or len(b) < 2:
        raise ValidationError("Cohen's d requires at least two values per group.")

    var_a = statistics.variance(a)
    var_b = statistics.variance(b)

    denominator_df = len(a) + len(b) - 2
    if denominator_df <= 0:
        raise ValidationError("invalid degrees of freedom for Cohen's d.")

    pooled_variance = (
        ((len(a) - 1) * var_a + (len(b) - 1) * var_b)
        / denominator_df
    )

    if pooled_variance == 0:
        value = 0.0 if statistics.fmean(a) == statistics.fmean(b) else math.copysign(float("inf"), statistics.fmean(a) - statistics.fmean(b))
    else:
        value = (
            statistics.fmean(a) - statistics.fmean(b)
        ) / math.sqrt(pooled_variance)

    if not math.isfinite(value):
        magnitude = "infinite"
    else:
        magnitude = classify_standardized_effect(value)

    return EffectSize(
        method="cohens_d",
        value=float(value),
        magnitude=magnitude,
    )


def paired_standardized_mean_difference(
    left: Iterable[float],
    right: Iterable[float],
) -> EffectSize:
    a = _values(left)
    b = _values(right)

    if len(a) != len(b):
        raise ValidationError("paired effect size requires equal-length samples.")
    if len(a) < 2:
        raise ValidationError("paired effect size requires at least two pairs.")

    differences = tuple(x - y for x, y in zip(a, b))
    mean_diff = statistics.fmean(differences)
    sd_diff = statistics.stdev(differences)

    if sd_diff == 0:
        value = 0.0 if mean_diff == 0 else math.copysign(float("inf"), mean_diff)
    else:
        value = mean_diff / sd_diff

    if not math.isfinite(value):
        magnitude = "infinite"
    else:
        magnitude = classify_standardized_effect(value)

    return EffectSize(
        method="paired_standardized_mean_difference",
        value=float(value),
        magnitude=magnitude,
    )
