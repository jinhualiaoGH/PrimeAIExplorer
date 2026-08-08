from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _finite(name: str, value: float | int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValidationError(f"{name} must be finite.")
    return value


@dataclass(frozen=True, slots=True)
class DiscoveryPolicy:
    cluster_distance_threshold: float = 1.5
    anomaly_z_threshold: float = 2.0
    regime_change_threshold: float = 1.0
    primary_axis_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        cluster = _finite(
            "cluster_distance_threshold",
            self.cluster_distance_threshold,
        )
        anomaly = _finite(
            "anomaly_z_threshold",
            self.anomaly_z_threshold,
        )
        regime = _finite(
            "regime_change_threshold",
            self.regime_change_threshold,
        )

        if cluster < 0:
            raise ValidationError(
                "cluster_distance_threshold cannot be negative."
            )
        if anomaly < 0:
            raise ValidationError(
                "anomaly_z_threshold cannot be negative."
            )
        if regime < 0:
            raise ValidationError(
                "regime_change_threshold cannot be negative."
            )

        object.__setattr__(
            self,
            "cluster_distance_threshold",
            cluster,
        )
        object.__setattr__(
            self,
            "anomaly_z_threshold",
            anomaly,
        )
        object.__setattr__(
            self,
            "regime_change_threshold",
            regime,
        )

        if self.primary_axis_id is not None:
            object.__setattr__(
                self,
                "primary_axis_id",
                _text(
                    "primary_axis_id",
                    self.primary_axis_id,
                ),
            )

        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "cluster_distance_threshold":
                self.cluster_distance_threshold,
            "anomaly_z_threshold":
                self.anomaly_z_threshold,
            "regime_change_threshold":
                self.regime_change_threshold,
            "primary_axis_id":
                self.primary_axis_id,
            "metadata":
                dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class BehavioralFeatureVector:
    target_id: str
    features: tuple[tuple[str, float], ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "target_id",
            _text("target_id", self.target_id),
        )

        features = tuple(
            (str(name), _finite("feature value", value))
            for name, value in self.features
        )

        if not features:
            raise ValidationError(
                "behavioral feature vector cannot be empty."
            )

        names = [name for name, _ in features]
        if any(not name.strip() for name in names):
            raise ValidationError(
                "feature names must be non-empty."
            )
        if len(names) != len(set(names)):
            raise ValidationError(
                "feature names must be unique."
            )

        object.__setattr__(
            self,
            "features",
            tuple(sorted(features)),
        )

    @property
    def feature_map(self) -> dict[str, float]:
        return dict(self.features)

    @property
    def vector_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j6.0",
            "target_id": self.target_id,
            "features": [
                [name, value]
                for name, value in self.features
            ],
        }


@dataclass(frozen=True, slots=True)
class BehavioralCluster:
    cluster_id: str
    target_ids: tuple[str, ...]
    centroid: tuple[tuple[str, float], ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "cluster_id",
            _text("cluster_id", self.cluster_id),
        )

        target_ids = tuple(sorted(set(self.target_ids)))
        if not target_ids:
            raise ValidationError(
                "behavioral cluster requires targets."
            )
        object.__setattr__(
            self,
            "target_ids",
            target_ids,
        )
        object.__setattr__(
            self,
            "centroid",
            tuple(sorted(self.centroid)),
        )

    @property
    def cluster_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j6.0",
            "cluster_id": self.cluster_id,
            "target_ids": list(self.target_ids),
            "centroid": [
                [name, value]
                for name, value in self.centroid
            ],
        }


@dataclass(frozen=True, slots=True)
class AnomalyRecord:
    target_id: str
    distance_to_centroid: float
    z_score: float
    anomalous: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "distance_to_centroid":
                self.distance_to_centroid,
            "z_score":
                self.z_score,
            "anomalous":
                self.anomalous,
        }


@dataclass(frozen=True, slots=True)
class RegimeTransition:
    axis_id: str
    left_value: Any
    right_value: Any
    change_score: float
    triggered: bool

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "axis_id",
            _text("axis_id", self.axis_id),
        )
        object.__setattr__(
            self,
            "change_score",
            _finite("change_score", self.change_score),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "axis_id": self.axis_id,
            "left_value": self.left_value,
            "right_value": self.right_value,
            "change_score": self.change_score,
            "triggered": self.triggered,
        }
