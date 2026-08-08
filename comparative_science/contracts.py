from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping, Sequence

from kernel.exceptions import ValidationError

from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{name} must be a positive integer.")
    return value


class MetricDirection(str, Enum):
    HIGHER_IS_BETTER = "higher_is_better"
    LOWER_IS_BETTER = "lower_is_better"
    DESCRIPTIVE = "descriptive"


class ComparisonMode(str, Enum):
    ALL_PAIRS = "all_pairs"
    BASELINE = "baseline"
    CUSTOM = "custom"


@dataclass(frozen=True, slots=True)
class ModelTargetRef:
    target_id: str
    provider: str
    model: str
    label: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "target_id", _text("target_id", self.target_id))
        object.__setattr__(self, "provider", _text("provider", self.provider))
        object.__setattr__(self, "model", _text("model", self.model))

        if self.label is not None:
            object.__setattr__(self, "label", _text("label", self.label))

        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "provider": self.provider,
            "model": self.model,
            "label": self.label,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class StudyInputRef:
    input_id: str
    version: str
    role: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "input_id", _text("input_id", self.input_id))
        object.__setattr__(self, "version", _text("version", self.version))
        object.__setattr__(self, "role", _text("role", self.role))
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "input_id": self.input_id,
            "version": self.version,
            "role": self.role,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class StudyAxis:
    axis_id: str
    values: tuple[Any, ...]
    ordered: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "axis_id", _text("axis_id", self.axis_id))

        values = tuple(self.values)
        if not values:
            raise ValidationError("StudyAxis.values cannot be empty.")

        canonical_values = [
            sha256_json({"value": value})
            for value in values
        ]
        if len(canonical_values) != len(set(canonical_values)):
            raise ValidationError("StudyAxis.values must be unique.")

        object.__setattr__(self, "values", values)
        object.__setattr__(self, "ordered", bool(self.ordered))
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "axis_id": self.axis_id,
            "values": list(self.values),
            "ordered": self.ordered,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class StudyMetricSpec:
    metric_id: str
    direction: MetricDirection
    unit: str | None = None
    description: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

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

        if self.unit is not None:
            object.__setattr__(self, "unit", _text("unit", self.unit))
        if self.description is not None:
            object.__setattr__(
                self,
                "description",
                _text("description", self.description),
            )

        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric_id": self.metric_id,
            "direction": self.direction.value,
            "unit": self.unit,
            "description": self.description,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class ReplicationPolicy:
    repetitions: int = 1
    minimum_successes: int = 1

    def __post_init__(self) -> None:
        repetitions = _positive_int("repetitions", self.repetitions)
        minimum_successes = _positive_int(
            "minimum_successes",
            self.minimum_successes,
        )
        if minimum_successes > repetitions:
            raise ValidationError(
                "minimum_successes cannot exceed repetitions."
            )
        object.__setattr__(self, "repetitions", repetitions)
        object.__setattr__(self, "minimum_successes", minimum_successes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "repetitions": self.repetitions,
            "minimum_successes": self.minimum_successes,
        }


@dataclass(frozen=True, slots=True)
class ComparisonPolicy:
    mode: ComparisonMode = ComparisonMode.ALL_PAIRS
    baseline_target_id: str | None = None
    custom_pairs: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.mode, ComparisonMode):
            try:
                object.__setattr__(
                    self,
                    "mode",
                    ComparisonMode(self.mode),
                )
            except Exception as exc:
                raise ValidationError("invalid comparison mode.") from exc

        baseline = self.baseline_target_id
        if baseline is not None:
            baseline = _text("baseline_target_id", baseline)
            object.__setattr__(self, "baseline_target_id", baseline)

        pairs = tuple(tuple(pair) for pair in self.custom_pairs)
        normalized: list[tuple[str, str]] = []
        for pair in pairs:
            if len(pair) != 2:
                raise ValidationError(
                    "custom comparison pairs must contain exactly two target IDs."
                )
            left = _text("custom pair left target", pair[0])
            right = _text("custom pair right target", pair[1])
            if left == right:
                raise ValidationError(
                    "custom comparison pair cannot compare a target with itself."
                )
            normalized.append((left, right))

        if len(normalized) != len(set(normalized)):
            raise ValidationError("custom comparison pairs must be unique.")

        object.__setattr__(
            self,
            "custom_pairs",
            tuple(sorted(normalized)),
        )

        if self.mode == ComparisonMode.BASELINE and baseline is None:
            raise ValidationError(
                "baseline comparison mode requires baseline_target_id."
            )
        if self.mode != ComparisonMode.BASELINE and baseline is not None:
            raise ValidationError(
                "baseline_target_id is only valid for baseline comparison mode."
            )
        if self.mode == ComparisonMode.CUSTOM and not normalized:
            raise ValidationError(
                "custom comparison mode requires custom_pairs."
            )
        if self.mode != ComparisonMode.CUSTOM and normalized:
            raise ValidationError(
                "custom_pairs are only valid for custom comparison mode."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value,
            "baseline_target_id": self.baseline_target_id,
            "custom_pairs": [list(pair) for pair in self.custom_pairs],
        }


@dataclass(frozen=True, slots=True)
class ComparativeStudyDefinition:
    study_id: str
    title: str
    task_family: str
    targets: tuple[ModelTargetRef, ...]
    inputs: tuple[StudyInputRef, ...]
    metrics: tuple[StudyMetricSpec, ...]
    axes: tuple[StudyAxis, ...] = ()
    replication_policy: ReplicationPolicy = field(
        default_factory=ReplicationPolicy
    )
    comparison_policy: ComparisonPolicy = field(
        default_factory=ComparisonPolicy
    )
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "study_id", _text("study_id", self.study_id))
        object.__setattr__(self, "title", _text("title", self.title))
        object.__setattr__(
            self,
            "task_family",
            _text("task_family", self.task_family),
        )

        targets = tuple(self.targets)
        if len(targets) < 2:
            raise ValidationError(
                "comparative study requires at least two targets."
            )
        if any(not isinstance(item, ModelTargetRef) for item in targets):
            raise ValidationError(
                "targets must contain ModelTargetRef values."
            )
        target_ids = [item.target_id for item in targets]
        if len(target_ids) != len(set(target_ids)):
            raise ValidationError("target IDs must be unique.")
        object.__setattr__(
            self,
            "targets",
            tuple(sorted(targets, key=lambda item: item.target_id)),
        )

        inputs = tuple(self.inputs)
        if not inputs:
            raise ValidationError("comparative study requires inputs.")
        if any(not isinstance(item, StudyInputRef) for item in inputs):
            raise ValidationError(
                "inputs must contain StudyInputRef values."
            )
        input_keys = [
            (item.role, item.input_id, item.version)
            for item in inputs
        ]
        if len(input_keys) != len(set(input_keys)):
            raise ValidationError("study input references must be unique.")
        object.__setattr__(
            self,
            "inputs",
            tuple(
                sorted(
                    inputs,
                    key=lambda item: (
                        item.role,
                        item.input_id,
                        item.version,
                    ),
                )
            ),
        )

        metrics = tuple(self.metrics)
        if not metrics:
            raise ValidationError("comparative study requires metrics.")
        if any(not isinstance(item, StudyMetricSpec) for item in metrics):
            raise ValidationError(
                "metrics must contain StudyMetricSpec values."
            )
        metric_ids = [item.metric_id for item in metrics]
        if len(metric_ids) != len(set(metric_ids)):
            raise ValidationError("metric IDs must be unique.")
        object.__setattr__(
            self,
            "metrics",
            tuple(sorted(metrics, key=lambda item: item.metric_id)),
        )

        axes = tuple(self.axes)
        if any(not isinstance(item, StudyAxis) for item in axes):
            raise ValidationError("axes must contain StudyAxis values.")
        axis_ids = [item.axis_id for item in axes]
        if len(axis_ids) != len(set(axis_ids)):
            raise ValidationError("axis IDs must be unique.")
        object.__setattr__(
            self,
            "axes",
            tuple(sorted(axes, key=lambda item: item.axis_id)),
        )

        if not isinstance(self.replication_policy, ReplicationPolicy):
            raise ValidationError(
                "replication_policy must be ReplicationPolicy."
            )
        if not isinstance(self.comparison_policy, ComparisonPolicy):
            raise ValidationError(
                "comparison_policy must be ComparisonPolicy."
            )

        target_id_set = set(target_ids)
        if (
            self.comparison_policy.mode == ComparisonMode.BASELINE
            and self.comparison_policy.baseline_target_id
            not in target_id_set
        ):
            raise ValidationError(
                "baseline_target_id must reference a study target."
            )
        if self.comparison_policy.mode == ComparisonMode.CUSTOM:
            for left, right in self.comparison_policy.custom_pairs:
                if left not in target_id_set or right not in target_id_set:
                    raise ValidationError(
                        "custom comparison pairs must reference study targets."
                    )

        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j1.0",
            "study_id": self.study_id,
            "title": self.title,
            "task_family": self.task_family,
            "targets": [item.to_dict() for item in self.targets],
            "inputs": [item.to_dict() for item in self.inputs],
            "metrics": [item.to_dict() for item in self.metrics],
            "axes": [item.to_dict() for item in self.axes],
            "replication_policy": self.replication_policy.to_dict(),
            "comparison_policy": self.comparison_policy.to_dict(),
            "metadata": dict(self.metadata),
        }

    @property
    def study_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["study_sha256"] = self.study_sha256
        return payload
