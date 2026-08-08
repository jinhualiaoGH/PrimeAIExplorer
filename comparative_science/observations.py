from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _finite_number(name: str, value: float | int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValidationError(f"{name} must be finite.")
    return value


@dataclass(frozen=True, slots=True)
class CellMetricObservation:
    observation_id: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    cell_id: str
    target_id: str
    metric_id: str
    value: float
    repetition: int
    coordinate: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in (
            "observation_id",
            "study_id",
            "study_sha256",
            "matrix_id",
            "matrix_sha256",
            "cell_id",
            "target_id",
            "metric_id",
        ):
            object.__setattr__(self, name, _text(name, getattr(self, name)))

        for name in ("study_sha256", "matrix_sha256"):
            value = getattr(self, name).lower()
            if len(value) != 64 or any(
                ch not in "0123456789abcdef"
                for ch in value
            ):
                raise ValidationError(
                    f"{name} must be a 64-character hexadecimal digest."
                )
            object.__setattr__(self, name, value)

        object.__setattr__(
            self,
            "value",
            _finite_number("value", self.value),
        )

        if (
            isinstance(self.repetition, bool)
            or not isinstance(self.repetition, int)
            or self.repetition <= 0
        ):
            raise ValidationError(
                "repetition must be a positive integer."
            )

        object.__setattr__(
            self,
            "coordinate",
            canonical_metadata(self.coordinate),
        )
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j3.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "cell_id": self.cell_id,
            "target_id": self.target_id,
            "metric_id": self.metric_id,
            "value": self.value,
            "repetition": self.repetition,
            "coordinate": dict(self.coordinate),
            "metadata": dict(self.metadata),
        }

    @property
    def observation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["observation_id"] = self.observation_id
        payload["observation_sha256"] = self.observation_sha256
        return payload
