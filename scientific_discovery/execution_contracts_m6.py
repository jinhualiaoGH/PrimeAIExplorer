from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any, Mapping

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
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


class ExperimentRunStatus(str, Enum):
    PLANNED = "planned"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class ExperimentRunSpec:
    run_id: str
    design_sha256: str
    replicate: int
    factor_assignments: tuple[tuple[str, str], ...]
    metric_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "run_id",
            _text("run_id", self.run_id),
        )
        object.__setattr__(
            self,
            "design_sha256",
            _sha("design_sha256", self.design_sha256),
        )
        if (
            isinstance(self.replicate, bool)
            or not isinstance(self.replicate, int)
            or self.replicate < 1
        ):
            raise ValidationError(
                "replicate must be a positive integer."
            )

        assignments = tuple(
            sorted(
                (
                    _text("factor_id", key),
                    _text("factor_level", value),
                )
                for key, value in self.factor_assignments
            )
        )
        if not assignments:
            raise ValidationError(
                "experiment run requires factor assignments."
            )
        metric_ids = tuple(
            sorted(
                {
                    _text("metric_id", item)
                    for item in self.metric_ids
                }
            )
        )
        if not metric_ids:
            raise ValidationError(
                "experiment run requires metric IDs."
            )

        object.__setattr__(
            self,
            "factor_assignments",
            assignments,
        )
        object.__setattr__(
            self,
            "metric_ids",
            metric_ids,
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "design_sha256": self.design_sha256,
            "replicate": self.replicate,
            "factor_assignments": [
                list(item)
                for item in self.factor_assignments
            ],
            "metric_ids": list(self.metric_ids),
        }

    @property
    def run_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["run_id"] = self.run_id
        payload["run_sha256"] = self.run_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ExperimentExecutionPlan:
    plan_id: str
    design_sha256: str
    runs: tuple[ExperimentRunSpec, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "plan_id",
            _text("plan_id", self.plan_id),
        )
        object.__setattr__(
            self,
            "design_sha256",
            _sha("design_sha256", self.design_sha256),
        )
        runs = tuple(
            sorted(
                self.runs,
                key=lambda item: item.run_sha256,
            )
        )
        if not runs:
            raise ValidationError(
                "execution plan requires runs."
            )
        if any(
            not isinstance(item, ExperimentRunSpec)
            for item in runs
        ):
            raise ValidationError(
                "runs must contain ExperimentRunSpec values."
            )
        if any(
            item.design_sha256 != self.design_sha256
            for item in runs
        ):
            raise ValidationError(
                "run design SHA mismatch."
            )
        hashes = [item.run_sha256 for item in runs]
        if len(hashes) != len(set(hashes)):
            raise ValidationError(
                "execution plan contains duplicate run identities."
            )
        object.__setattr__(self, "runs", runs)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "design_sha256": self.design_sha256,
            "run_sha256s": [
                item.run_sha256
                for item in self.runs
            ],
        }

    @property
    def plan_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["plan_id"] = self.plan_id
        payload["runs"] = [item.to_dict() for item in self.runs]
        payload["plan_sha256"] = self.plan_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ExperimentRunObservation:
    observation_id: str
    run_sha256: str
    metric_id: str
    value: float
    reliability: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "observation_id",
            _text("observation_id", self.observation_id),
        )
        object.__setattr__(
            self,
            "run_sha256",
            _sha("run_sha256", self.run_sha256),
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
            "reliability",
            _unit("reliability", self.reliability),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "run_sha256": self.run_sha256,
            "metric_id": self.metric_id,
            "value": self.value,
            "reliability": self.reliability,
        }

    @property
    def observation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["observation_id"] = self.observation_id
        payload["observation_sha256"] = self.observation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ExperimentRunResult:
    run_sha256: str
    status: ExperimentRunStatus
    observations: tuple[ExperimentRunObservation, ...]
    source_result_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "run_sha256",
            _sha("run_sha256", self.run_sha256),
        )
        if not isinstance(self.status, ExperimentRunStatus):
            raise ValidationError(
                "status must be ExperimentRunStatus."
            )
        observations = tuple(
            sorted(
                self.observations,
                key=lambda item: item.observation_sha256,
            )
        )
        if self.status is ExperimentRunStatus.SUCCEEDED and not observations:
            raise ValidationError(
                "successful experiment run requires observations."
            )
        if any(
            not isinstance(item, ExperimentRunObservation)
            for item in observations
        ):
            raise ValidationError(
                "observations must contain ExperimentRunObservation values."
            )
        if any(
            item.run_sha256 != self.run_sha256
            for item in observations
        ):
            raise ValidationError(
                "run observation SHA mismatch."
            )
        object.__setattr__(self, "observations", observations)
        object.__setattr__(
            self,
            "source_result_sha256",
            _sha(
                "source_result_sha256",
                self.source_result_sha256,
            ),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "run_sha256": self.run_sha256,
            "status": self.status.value,
            "observation_sha256s": [
                item.observation_sha256
                for item in self.observations
            ],
            "source_result_sha256": self.source_result_sha256,
        }

    @property
    def result_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class ExperimentExecutionResult:
    execution_id: str
    plan_sha256: str
    run_results: tuple[ExperimentRunResult, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "execution_id",
            _text("execution_id", self.execution_id),
        )
        object.__setattr__(
            self,
            "plan_sha256",
            _sha("plan_sha256", self.plan_sha256),
        )
        results = tuple(
            sorted(
                self.run_results,
                key=lambda item: item.run_sha256,
            )
        )
        if not results:
            raise ValidationError(
                "execution result requires run results."
            )
        if any(
            not isinstance(item, ExperimentRunResult)
            for item in results
        ):
            raise ValidationError(
                "run_results must contain ExperimentRunResult values."
            )
        hashes = [item.run_sha256 for item in results]
        if len(hashes) != len(set(hashes)):
            raise ValidationError(
                "execution result contains duplicate run identities."
            )
        object.__setattr__(self, "run_results", results)

    @property
    def successful_results(self) -> tuple[ExperimentRunResult, ...]:
        return tuple(
            item
            for item in self.run_results
            if item.status is ExperimentRunStatus.SUCCEEDED
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "plan_sha256": self.plan_sha256,
            "result_sha256s": [
                item.result_sha256
                for item in self.run_results
            ],
        }

    @property
    def execution_sha256(self) -> str:
        return sha256_json(self.identity_payload())
