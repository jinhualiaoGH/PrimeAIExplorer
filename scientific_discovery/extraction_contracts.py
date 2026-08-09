from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _optional_text(name: str, value: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be a string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(
        char not in "0123456789abcdef"
        for char in value
    ):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite.")
    return value


def _unit(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


class ObservationRelation(str, Enum):
    ABOVE_EXPECTED = "above_expected"
    BELOW_EXPECTED = "below_expected"
    SHIFT = "shift"
    STABLE = "stable"
    DISCONTINUITY = "discontinuity"
    ASSOCIATION = "association"


@dataclass(frozen=True, slots=True)
class DiscoveryObservation:
    observation_id: str
    metric_id: str
    value: float
    reference_value: float
    strength: float
    relation: ObservationRelation
    artifact_sha256: str
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "observation_id",
            _text("observation_id", self.observation_id),
        )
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
        object.__setattr__(
            self,
            "reference_value",
            _finite("reference_value", self.reference_value),
        )
        object.__setattr__(
            self,
            "strength",
            _unit("strength", self.strength),
        )
        if not isinstance(self.relation, ObservationRelation):
            raise ValidationError(
                "relation must be ObservationRelation."
            )
        object.__setattr__(
            self,
            "artifact_sha256",
            _sha("artifact_sha256", self.artifact_sha256),
        )
        object.__setattr__(
            self,
            "description",
            _optional_text("description", self.description),
        )

    @property
    def delta(self) -> float:
        return self.value - self.reference_value

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m2.0",
            "observation_id": self.observation_id,
            "metric_id": self.metric_id,
            "value": self.value,
            "reference_value": self.reference_value,
            "strength": self.strength,
            "relation": self.relation.value,
            "artifact_sha256": self.artifact_sha256,
            "description": self.description,
        }

    @property
    def observation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["delta"] = self.delta
        payload["observation_sha256"] = self.observation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class CandidateExtractionPolicy:
    minimum_strength: float = 0.5
    minimum_salience: float = 0.5
    default_novelty: float = 0.5
    default_reproducibility: float = 0.5
    merge_same_metric_relation: bool = True

    def __post_init__(self) -> None:
        for name in (
            "minimum_strength",
            "minimum_salience",
            "default_novelty",
            "default_reproducibility",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )
        object.__setattr__(
            self,
            "merge_same_metric_relation",
            bool(self.merge_same_metric_relation),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_strength": self.minimum_strength,
            "minimum_salience": self.minimum_salience,
            "default_novelty": self.default_novelty,
            "default_reproducibility": self.default_reproducibility,
            "merge_same_metric_relation": self.merge_same_metric_relation,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m2.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class CandidateExtractionRecord:
    observation_sha256s: tuple[str, ...]
    candidate_sha256: str

    def __post_init__(self) -> None:
        observation_sha256s = tuple(
            sorted(
                {
                    _sha("observation_sha256", item)
                    for item in self.observation_sha256s
                }
            )
        )
        if not observation_sha256s:
            raise ValidationError(
                "extraction record requires observation SHA values."
            )
        object.__setattr__(
            self,
            "observation_sha256s",
            observation_sha256s,
        )
        object.__setattr__(
            self,
            "candidate_sha256",
            _sha("candidate_sha256", self.candidate_sha256),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "observation_sha256s": list(self.observation_sha256s),
            "candidate_sha256": self.candidate_sha256,
        }


@dataclass(frozen=True, slots=True)
class CandidateExtractionResult:
    extraction_id: str
    program_id: str
    program_sha256: str
    policy_sha256: str
    source_artifact_sha256s: tuple[str, ...]
    observation_sha256s: tuple[str, ...]
    records: tuple[CandidateExtractionRecord, ...]
    candidate_batch_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "extraction_id",
            _text("extraction_id", self.extraction_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "policy_sha256",
            "candidate_batch_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        source_artifact_sha256s = tuple(
            sorted(
                {
                    _sha("source_artifact_sha256", item)
                    for item in self.source_artifact_sha256s
                }
            )
        )
        observation_sha256s = tuple(
            sorted(
                {
                    _sha("observation_sha256", item)
                    for item in self.observation_sha256s
                }
            )
        )
        records = tuple(
            sorted(
                self.records,
                key=lambda item: item.candidate_sha256,
            )
        )

        if not source_artifact_sha256s:
            raise ValidationError(
                "extraction result requires source artifact SHA values."
            )
        if not observation_sha256s:
            raise ValidationError(
                "extraction result requires observation SHA values."
            )
        if not records:
            raise ValidationError(
                "extraction result requires records."
            )
        if any(
            not isinstance(item, CandidateExtractionRecord)
            for item in records
        ):
            raise ValidationError(
                "records must contain CandidateExtractionRecord values."
            )

        object.__setattr__(
            self,
            "source_artifact_sha256s",
            source_artifact_sha256s,
        )
        object.__setattr__(
            self,
            "observation_sha256s",
            observation_sha256s,
        )
        object.__setattr__(
            self,
            "records",
            records,
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m2.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "policy_sha256": self.policy_sha256,
            "source_artifact_sha256s": list(
                self.source_artifact_sha256s
            ),
            "observation_sha256s": list(
                self.observation_sha256s
            ),
            "records": [
                item.to_dict()
                for item in self.records
            ],
            "candidate_batch_sha256":
                self.candidate_batch_sha256,
        }

    @property
    def extraction_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["extraction_id"] = self.extraction_id
        payload["extraction_sha256"] = self.extraction_sha256
        return payload
