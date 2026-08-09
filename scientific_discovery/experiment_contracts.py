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


def _nonnegative(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0:
        raise ValidationError(f"{name} must be non-negative.")
    return value


def _unit(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


class ExperimentalFactorRole(str, Enum):
    INDEPENDENT = "independent"
    CONTROLLED = "controlled"
    BLOCKING = "blocking"


class ExperimentalControlKind(str, Enum):
    BASELINE = "baseline"
    NEGATIVE = "negative"
    POSITIVE = "positive"
    PROCESS = "process"


class MeasurementDirection(str, Enum):
    INCREASE = "increase"
    DECREASE = "decrease"
    STABLE = "stable"
    SHIFT = "shift"
    DISAPPEAR = "disappear"
    REPLICATE = "replicate"


class ExperimentDesignDecision(str, Enum):
    SELECT = "select"
    HOLD = "hold"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class ExperimentalFactor:
    factor_id: str
    name: str
    role: ExperimentalFactorRole
    levels: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "factor_id",
            _text("factor_id", self.factor_id),
        )
        object.__setattr__(
            self,
            "name",
            _text("name", self.name),
        )
        if not isinstance(self.role, ExperimentalFactorRole):
            raise ValidationError(
                "role must be ExperimentalFactorRole."
            )
        levels = tuple(
            sorted(
                {
                    _text("level", item)
                    for item in self.levels
                }
            )
        )
        if len(levels) < 2:
            raise ValidationError(
                "experimental factor requires at least two levels."
            )
        object.__setattr__(self, "levels", levels)

    def to_dict(self) -> dict[str, Any]:
        return {
            "factor_id": self.factor_id,
            "name": self.name,
            "role": self.role.value,
            "levels": list(self.levels),
        }


@dataclass(frozen=True, slots=True)
class ExperimentalControl:
    control_id: str
    kind: ExperimentalControlKind
    description: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "control_id",
            _text("control_id", self.control_id),
        )
        if not isinstance(self.kind, ExperimentalControlKind):
            raise ValidationError(
                "kind must be ExperimentalControlKind."
            )
        object.__setattr__(
            self,
            "description",
            _text("description", self.description),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "control_id": self.control_id,
            "kind": self.kind.value,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class ExperimentalMeasurement:
    measurement_id: str
    metric_id: str
    expected_direction: MeasurementDirection
    minimum_effect: float
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "measurement_id",
            _text("measurement_id", self.measurement_id),
        )
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        if not isinstance(
            self.expected_direction,
            MeasurementDirection,
        ):
            raise ValidationError(
                "expected_direction must be MeasurementDirection."
            )
        object.__setattr__(
            self,
            "minimum_effect",
            _nonnegative("minimum_effect", self.minimum_effect),
        )
        object.__setattr__(
            self,
            "description",
            _optional_text("description", self.description),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "measurement_id": self.measurement_id,
            "metric_id": self.metric_id,
            "expected_direction": self.expected_direction.value,
            "minimum_effect": self.minimum_effect,
            "description": self.description,
        }


@dataclass(frozen=True, slots=True)
class HypothesisDiscriminationTarget:
    target_id: str
    left_hypothesis_sha256: str
    right_hypothesis_sha256: str
    prediction_sha256s: tuple[str, ...]
    discrimination_strength: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "target_id",
            _text("target_id", self.target_id),
        )
        left = _sha(
            "left_hypothesis_sha256",
            self.left_hypothesis_sha256,
        )
        right = _sha(
            "right_hypothesis_sha256",
            self.right_hypothesis_sha256,
        )
        if left == right:
            raise ValidationError(
                "discrimination target requires distinct hypotheses."
            )
        object.__setattr__(
            self,
            "left_hypothesis_sha256",
            left,
        )
        object.__setattr__(
            self,
            "right_hypothesis_sha256",
            right,
        )
        predictions = tuple(
            sorted(
                {
                    _sha("prediction_sha256", item)
                    for item in self.prediction_sha256s
                }
            )
        )
        if not predictions:
            raise ValidationError(
                "discrimination target requires prediction SHA values."
            )
        object.__setattr__(
            self,
            "prediction_sha256s",
            predictions,
        )
        object.__setattr__(
            self,
            "discrimination_strength",
            _unit(
                "discrimination_strength",
                self.discrimination_strength,
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "left_hypothesis_sha256":
                self.left_hypothesis_sha256,
            "right_hypothesis_sha256":
                self.right_hypothesis_sha256,
            "prediction_sha256s":
                list(self.prediction_sha256s),
            "discrimination_strength":
                self.discrimination_strength,
        }


@dataclass(frozen=True, slots=True)
class ExperimentResourceEstimate:
    run_count: int
    cost_units: float
    wall_time_units: float

    def __post_init__(self) -> None:
        if (
            isinstance(self.run_count, bool)
            or not isinstance(self.run_count, int)
            or self.run_count < 1
        ):
            raise ValidationError(
                "run_count must be a positive integer."
            )
        object.__setattr__(
            self,
            "cost_units",
            _nonnegative("cost_units", self.cost_units),
        )
        object.__setattr__(
            self,
            "wall_time_units",
            _nonnegative(
                "wall_time_units",
                self.wall_time_units,
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_count": self.run_count,
            "cost_units": self.cost_units,
            "wall_time_units": self.wall_time_units,
        }


@dataclass(frozen=True, slots=True)
class ScientificExperimentDesign:
    design_id: str
    generation_sha256: str
    competition_sha256: str
    factors: tuple[ExperimentalFactor, ...]
    controls: tuple[ExperimentalControl, ...]
    measurements: tuple[ExperimentalMeasurement, ...]
    discrimination_targets: tuple[HypothesisDiscriminationTarget, ...]
    replication_count: int
    randomization_required: bool
    resource_estimate: ExperimentResourceEstimate
    expected_information_gain: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "design_id",
            _text("design_id", self.design_id),
        )
        object.__setattr__(
            self,
            "generation_sha256",
            _sha("generation_sha256", self.generation_sha256),
        )
        object.__setattr__(
            self,
            "competition_sha256",
            _sha("competition_sha256", self.competition_sha256),
        )

        factors = tuple(
            sorted(
                self.factors,
                key=lambda item: item.factor_id,
            )
        )
        controls = tuple(
            sorted(
                self.controls,
                key=lambda item: item.control_id,
            )
        )
        measurements = tuple(
            sorted(
                self.measurements,
                key=lambda item: item.measurement_id,
            )
        )
        targets = tuple(
            sorted(
                self.discrimination_targets,
                key=lambda item: item.target_id,
            )
        )

        if not factors:
            raise ValidationError(
                "experiment design requires factors."
            )
        if not controls:
            raise ValidationError(
                "experiment design requires controls."
            )
        if not measurements:
            raise ValidationError(
                "experiment design requires measurements."
            )
        if not targets:
            raise ValidationError(
                "experiment design requires discrimination targets."
            )

        if any(
            not isinstance(item, ExperimentalFactor)
            for item in factors
        ):
            raise ValidationError(
                "factors must contain ExperimentalFactor values."
            )
        if any(
            not isinstance(item, ExperimentalControl)
            for item in controls
        ):
            raise ValidationError(
                "controls must contain ExperimentalControl values."
            )
        if any(
            not isinstance(item, ExperimentalMeasurement)
            for item in measurements
        ):
            raise ValidationError(
                "measurements must contain ExperimentalMeasurement values."
            )
        if any(
            not isinstance(item, HypothesisDiscriminationTarget)
            for item in targets
        ):
            raise ValidationError(
                "discrimination_targets must contain HypothesisDiscriminationTarget values."
            )

        object.__setattr__(self, "factors", factors)
        object.__setattr__(self, "controls", controls)
        object.__setattr__(self, "measurements", measurements)
        object.__setattr__(
            self,
            "discrimination_targets",
            targets,
        )

        if (
            isinstance(self.replication_count, bool)
            or not isinstance(self.replication_count, int)
            or self.replication_count < 2
        ):
            raise ValidationError(
                "replication_count must be at least 2."
            )

        object.__setattr__(
            self,
            "randomization_required",
            bool(self.randomization_required),
        )

        if not isinstance(
            self.resource_estimate,
            ExperimentResourceEstimate,
        ):
            raise ValidationError(
                "resource_estimate must be ExperimentResourceEstimate."
            )

        object.__setattr__(
            self,
            "expected_information_gain",
            _unit(
                "expected_information_gain",
                self.expected_information_gain,
            ),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m5.0",
            "generation_sha256": self.generation_sha256,
            "competition_sha256": self.competition_sha256,
            "factors": [
                item.to_dict()
                for item in self.factors
            ],
            "controls": [
                item.to_dict()
                for item in self.controls
            ],
            "measurements": [
                item.to_dict()
                for item in self.measurements
            ],
            "discrimination_targets": [
                item.to_dict()
                for item in self.discrimination_targets
            ],
            "replication_count": self.replication_count,
            "randomization_required": self.randomization_required,
            "resource_estimate": self.resource_estimate.to_dict(),
            "expected_information_gain":
                self.expected_information_gain,
        }

    @property
    def design_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["design_id"] = self.design_id
        payload["design_sha256"] = self.design_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ExperimentDesignPolicy:
    minimum_discrimination_strength: float = 0.50
    minimum_information_gain: float = 0.50
    default_replication_count: int = 3
    randomization_required: bool = True
    max_run_count: int = 100
    max_cost_units: float = 1000.0
    max_wall_time_units: float = 1000.0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "minimum_discrimination_strength",
            _unit(
                "minimum_discrimination_strength",
                self.minimum_discrimination_strength,
            ),
        )
        object.__setattr__(
            self,
            "minimum_information_gain",
            _unit(
                "minimum_information_gain",
                self.minimum_information_gain,
            ),
        )
        if (
            isinstance(self.default_replication_count, bool)
            or not isinstance(self.default_replication_count, int)
            or self.default_replication_count < 2
        ):
            raise ValidationError(
                "default_replication_count must be at least 2."
            )
        object.__setattr__(
            self,
            "randomization_required",
            bool(self.randomization_required),
        )
        if (
            isinstance(self.max_run_count, bool)
            or not isinstance(self.max_run_count, int)
            or self.max_run_count < 1
        ):
            raise ValidationError(
                "max_run_count must be a positive integer."
            )
        object.__setattr__(
            self,
            "max_cost_units",
            _nonnegative("max_cost_units", self.max_cost_units),
        )
        object.__setattr__(
            self,
            "max_wall_time_units",
            _nonnegative(
                "max_wall_time_units",
                self.max_wall_time_units,
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_discrimination_strength":
                self.minimum_discrimination_strength,
            "minimum_information_gain":
                self.minimum_information_gain,
            "default_replication_count":
                self.default_replication_count,
            "randomization_required":
                self.randomization_required,
            "max_run_count": self.max_run_count,
            "max_cost_units": self.max_cost_units,
            "max_wall_time_units": self.max_wall_time_units,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m5.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class ExperimentDesignEvaluation:
    design_id: str
    design_sha256: str
    discrimination_score: float
    information_gain_score: float
    efficiency_score: float
    decision: ExperimentDesignDecision
    rank: int

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "design_id",
            _text("design_id", self.design_id),
        )
        object.__setattr__(
            self,
            "design_sha256",
            _sha("design_sha256", self.design_sha256),
        )
        for name in (
            "discrimination_score",
            "information_gain_score",
            "efficiency_score",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )
        if not isinstance(self.decision, ExperimentDesignDecision):
            raise ValidationError(
                "decision must be ExperimentDesignDecision."
            )
        if (
            isinstance(self.rank, bool)
            or not isinstance(self.rank, int)
            or self.rank < 1
        ):
            raise ValidationError(
                "rank must be a positive integer."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m5.0",
            "design_sha256": self.design_sha256,
            "discrimination_score": self.discrimination_score,
            "information_gain_score": self.information_gain_score,
            "efficiency_score": self.efficiency_score,
            "decision": self.decision.value,
            "rank": self.rank,
        }

    @property
    def evaluation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["design_id"] = self.design_id
        payload["evaluation_sha256"] = self.evaluation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ExperimentDesignResult:
    result_id: str
    program_id: str
    program_sha256: str
    generation_sha256: str
    competition_sha256: str
    policy_sha256: str
    designs: tuple[ScientificExperimentDesign, ...]
    evaluations: tuple[ExperimentDesignEvaluation, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "result_id",
            _text("result_id", self.result_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "generation_sha256",
            "competition_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        designs = tuple(
            sorted(
                self.designs,
                key=lambda item: item.design_sha256,
            )
        )
        evaluations = tuple(
            sorted(
                self.evaluations,
                key=lambda item: (
                    item.rank,
                    item.design_sha256,
                ),
            )
        )

        if not designs:
            raise ValidationError(
                "experiment design result requires designs."
            )
        if len(designs) != len(evaluations):
            raise ValidationError(
                "design/evaluation counts must match."
            )
        if any(
            not isinstance(item, ScientificExperimentDesign)
            for item in designs
        ):
            raise ValidationError(
                "designs must contain ScientificExperimentDesign values."
            )
        if any(
            not isinstance(item, ExperimentDesignEvaluation)
            for item in evaluations
        ):
            raise ValidationError(
                "evaluations must contain ExperimentDesignEvaluation values."
            )

        design_hashes = {
            item.design_sha256
            for item in designs
        }
        evaluation_hashes = {
            item.design_sha256
            for item in evaluations
        }
        if design_hashes != evaluation_hashes:
            raise ValidationError(
                "evaluations must account for every design."
            )

        ranks = [
            item.rank
            for item in evaluations
        ]
        if ranks != list(range(1, len(evaluations) + 1)):
            raise ValidationError(
                "experiment design ranks must be contiguous from 1."
            )

        object.__setattr__(self, "designs", designs)
        object.__setattr__(self, "evaluations", evaluations)

    @property
    def selected_evaluations(self) -> tuple[ExperimentDesignEvaluation, ...]:
        return tuple(
            item
            for item in self.evaluations
            if item.decision is ExperimentDesignDecision.SELECT
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m5.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "generation_sha256": self.generation_sha256,
            "competition_sha256": self.competition_sha256,
            "policy_sha256": self.policy_sha256,
            "design_sha256s": [
                item.design_sha256
                for item in self.designs
            ],
            "evaluation_sha256s": [
                item.evaluation_sha256
                for item in self.evaluations
            ],
        }

    @property
    def result_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["result_id"] = self.result_id
        payload["designs"] = [
            item.to_dict()
            for item in self.designs
        ]
        payload["evaluations"] = [
            item.to_dict()
            for item in self.evaluations
        ]
        payload["result_sha256"] = self.result_sha256
        return payload
