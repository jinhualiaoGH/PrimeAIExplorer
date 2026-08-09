from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .identity import sha256_json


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
class ObservationMetricValue:
    metric_id: str
    value: float
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        object.__setattr__(
            self,
            "value",
            _finite("value", self.value),
        )
        if not isinstance(self.metadata, Mapping):
            raise ValidationError("metadata must be a mapping.")
        object.__setattr__(
            self,
            "metadata",
            {
                str(key): self.metadata[key]
                for key in sorted(
                    self.metadata,
                    key=lambda item: str(item),
                )
            },
        )

    @property
    def metric_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "value": self.value,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ObservationAdaptationRecord:
    observation_id: str
    campaign_sha256: str
    graph_sha256: str
    state_sha256: str
    node_id: str
    run_id: str
    target_id: str
    input_id: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    cell_id: str
    repetition: int
    metric_id: str
    value: float
    source_result_sha256: str
    coordinate: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in (
            "observation_id",
            "campaign_sha256",
            "graph_sha256",
            "state_sha256",
            "node_id",
            "run_id",
            "target_id",
            "input_id",
            "study_id",
            "study_sha256",
            "matrix_id",
            "matrix_sha256",
            "cell_id",
            "metric_id",
            "source_result_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

        if isinstance(self.repetition, bool) or not isinstance(self.repetition, int):
            raise ValidationError("repetition must be an integer.")
        if self.repetition <= 0:
            raise ValidationError("repetition must be positive.")

        object.__setattr__(
            self,
            "value",
            _finite("value", self.value),
        )

        if not isinstance(self.coordinate, Mapping):
            raise ValidationError("coordinate must be a mapping.")

        object.__setattr__(
            self,
            "coordinate",
            {
                str(key): self.coordinate[key]
                for key in sorted(
                    self.coordinate,
                    key=lambda item: str(item),
                )
            },
        )

    @property
    def adaptation_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "k5.0",
            "observation_id": self.observation_id,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "state_sha256": self.state_sha256,
            "node_id": self.node_id,
            "run_id": self.run_id,
            "target_id": self.target_id,
            "input_id": self.input_id,
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "cell_id": self.cell_id,
            "repetition": self.repetition,
            "metric_id": self.metric_id,
            "value": self.value,
            "source_result_sha256": self.source_result_sha256,
            "coordinate": dict(self.coordinate),
        }
