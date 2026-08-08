from __future__ import annotations

from dataclasses import dataclass, field
from itertools import product
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .contracts import (
    ComparativeStudyDefinition,
    ComparisonMode,
    ModelTargetRef,
    StudyAxis,
)
from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{name} must be a positive integer.")
    return value


@dataclass(frozen=True, slots=True)
class MatrixCoordinate:
    axis_values: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.axis_values, Mapping):
            raise ValidationError("axis_values must be a mapping.")
        normalized = canonical_metadata(self.axis_values)
        object.__setattr__(self, "axis_values", normalized)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.axis_values)

    @property
    def coordinate_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "j2.0",
                "axis_values": self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class ExperimentalCell:
    cell_id: str
    study_id: str
    study_sha256: str
    target: ModelTargetRef
    coordinate: MatrixCoordinate
    repetition: int
    input_keys: tuple[tuple[str, str, str], ...]
    metric_ids: tuple[str, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("cell_id", "study_id", "study_sha256"):
            object.__setattr__(self, name, _text(name, getattr(self, name)))

        if len(self.study_sha256) != 64 or any(
            char not in "0123456789abcdefABCDEF"
            for char in self.study_sha256
        ):
            raise ValidationError(
                "study_sha256 must be a 64-character hexadecimal digest."
            )
        object.__setattr__(self, "study_sha256", self.study_sha256.lower())

        if not isinstance(self.target, ModelTargetRef):
            raise ValidationError("target must be ModelTargetRef.")
        if not isinstance(self.coordinate, MatrixCoordinate):
            raise ValidationError("coordinate must be MatrixCoordinate.")

        object.__setattr__(
            self,
            "repetition",
            _positive_int("repetition", self.repetition),
        )

        input_keys = tuple(tuple(item) for item in self.input_keys)
        if any(len(item) != 3 for item in input_keys):
            raise ValidationError(
                "input_keys must contain (role, input_id, version) triples."
            )
        object.__setattr__(
            self,
            "input_keys",
            tuple(sorted(input_keys)),
        )

        metric_ids = tuple(sorted(set(self.metric_ids)))
        if not metric_ids:
            raise ValidationError("metric_ids cannot be empty.")
        if any(not isinstance(item, str) or not item.strip() for item in metric_ids):
            raise ValidationError("metric_ids must contain non-empty strings.")
        object.__setattr__(self, "metric_ids", metric_ids)

        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j2.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "target": self.target.to_dict(),
            "coordinate": self.coordinate.to_dict(),
            "repetition": self.repetition,
            "input_keys": [list(item) for item in self.input_keys],
            "metric_ids": list(self.metric_ids),
            "metadata": dict(self.metadata),
        }

    @property
    def cell_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["cell_id"] = self.cell_id
        payload["cell_sha256"] = self.cell_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ComparisonPair:
    left_target_id: str
    right_target_id: str

    def __post_init__(self) -> None:
        left = _text("left_target_id", self.left_target_id)
        right = _text("right_target_id", self.right_target_id)
        if left == right:
            raise ValidationError("comparison pair cannot compare a target with itself.")
        object.__setattr__(self, "left_target_id", left)
        object.__setattr__(self, "right_target_id", right)

    def to_dict(self) -> dict[str, str]:
        return {
            "left_target_id": self.left_target_id,
            "right_target_id": self.right_target_id,
        }


@dataclass(frozen=True, slots=True)
class ExperimentalMatrix:
    matrix_id: str
    study_id: str
    study_sha256: str
    cells: tuple[ExperimentalCell, ...]
    comparison_pairs: tuple[ComparisonPair, ...]
    axis_ids: tuple[str, ...]
    target_ids: tuple[str, ...]
    repetitions: int

    def __post_init__(self) -> None:
        for name in ("matrix_id", "study_id", "study_sha256"):
            object.__setattr__(self, name, _text(name, getattr(self, name)))

        cells = tuple(self.cells)
        if not cells:
            raise ValidationError("experimental matrix requires cells.")
        if any(not isinstance(item, ExperimentalCell) for item in cells):
            raise ValidationError("cells must contain ExperimentalCell values.")

        cell_ids = [item.cell_id for item in cells]
        if len(cell_ids) != len(set(cell_ids)):
            raise ValidationError("matrix cell IDs must be unique.")

        object.__setattr__(
            self,
            "cells",
            tuple(sorted(cells, key=lambda item: item.cell_id)),
        )

        pairs = tuple(self.comparison_pairs)
        if any(not isinstance(item, ComparisonPair) for item in pairs):
            raise ValidationError("comparison_pairs must contain ComparisonPair values.")
        pair_keys = [
            (item.left_target_id, item.right_target_id)
            for item in pairs
        ]
        if len(pair_keys) != len(set(pair_keys)):
            raise ValidationError("comparison pairs must be unique.")
        object.__setattr__(
            self,
            "comparison_pairs",
            tuple(
                sorted(
                    pairs,
                    key=lambda item: (
                        item.left_target_id,
                        item.right_target_id,
                    ),
                )
            ),
        )

        object.__setattr__(self, "axis_ids", tuple(sorted(set(self.axis_ids))))
        object.__setattr__(self, "target_ids", tuple(sorted(set(self.target_ids))))
        object.__setattr__(
            self,
            "repetitions",
            _positive_int("repetitions", self.repetitions),
        )

    @property
    def cell_count(self) -> int:
        return len(self.cells)

    @property
    def comparison_pair_count(self) -> int:
        return len(self.comparison_pairs)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j2.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "cells": [item.to_dict() for item in self.cells],
            "comparison_pairs": [item.to_dict() for item in self.comparison_pairs],
            "axis_ids": list(self.axis_ids),
            "target_ids": list(self.target_ids),
            "repetitions": self.repetitions,
        }

    @property
    def matrix_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["matrix_id"] = self.matrix_id
        payload["matrix_sha256"] = self.matrix_sha256
        payload["cell_count"] = self.cell_count
        payload["comparison_pair_count"] = self.comparison_pair_count
        return payload


class ExperimentalMatrixBuilder:
    def build(
        self,
        study: ComparativeStudyDefinition,
        *,
        matrix_id: str | None = None,
    ) -> ExperimentalMatrix:
        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError(
                "study must be ComparativeStudyDefinition."
            )

        axis_ids = tuple(axis.axis_id for axis in study.axes)
        coordinates = self._coordinates(study.axes)
        repetitions = study.replication_policy.repetitions

        input_keys = tuple(
            (
                item.role,
                item.input_id,
                item.version,
            )
            for item in study.inputs
        )
        metric_ids = tuple(item.metric_id for item in study.metrics)

        cells: list[ExperimentalCell] = []

        for target in study.targets:
            for coordinate in coordinates:
                for repetition in range(1, repetitions + 1):
                    seed = {
                        "study_sha256": study.study_sha256,
                        "target_id": target.target_id,
                        "coordinate": coordinate.to_dict(),
                        "repetition": repetition,
                        "input_keys": [list(item) for item in input_keys],
                        "metric_ids": list(metric_ids),
                    }
                    cell_id = (
                        "CELL-"
                        + sha256_json(seed)[:20].upper()
                    )

                    cells.append(
                        ExperimentalCell(
                            cell_id=cell_id,
                            study_id=study.study_id,
                            study_sha256=study.study_sha256,
                            target=target,
                            coordinate=coordinate,
                            repetition=repetition,
                            input_keys=input_keys,
                            metric_ids=metric_ids,
                            metadata={
                                "task_family": study.task_family,
                            },
                        )
                    )

        pairs = self._comparison_pairs(study)

        matrix_seed = {
            "study_sha256": study.study_sha256,
            "cell_ids": sorted(item.cell_id for item in cells),
            "comparison_pairs": [item.to_dict() for item in pairs],
        }
        resolved_matrix_id = (
            matrix_id.strip()
            if isinstance(matrix_id, str) and matrix_id.strip()
            else "MATRIX-" + sha256_json(matrix_seed)[:20].upper()
        )

        return ExperimentalMatrix(
            matrix_id=resolved_matrix_id,
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            cells=tuple(cells),
            comparison_pairs=tuple(pairs),
            axis_ids=axis_ids,
            target_ids=tuple(item.target_id for item in study.targets),
            repetitions=repetitions,
        )

    @staticmethod
    def _coordinates(
        axes: tuple[StudyAxis, ...],
    ) -> tuple[MatrixCoordinate, ...]:
        if not axes:
            return (MatrixCoordinate({}),)

        ordered_axes = tuple(sorted(axes, key=lambda item: item.axis_id))
        value_product = product(*(axis.values for axis in ordered_axes))

        return tuple(
            MatrixCoordinate(
                {
                    axis.axis_id: value
                    for axis, value in zip(ordered_axes, values)
                }
            )
            for values in value_product
        )

    @staticmethod
    def _comparison_pairs(
        study: ComparativeStudyDefinition,
    ) -> tuple[ComparisonPair, ...]:
        policy = study.comparison_policy
        target_ids = tuple(item.target_id for item in study.targets)

        if policy.mode == ComparisonMode.ALL_PAIRS:
            return tuple(
                ComparisonPair(target_ids[i], target_ids[j])
                for i in range(len(target_ids))
                for j in range(i + 1, len(target_ids))
            )

        if policy.mode == ComparisonMode.BASELINE:
            baseline = policy.baseline_target_id
            return tuple(
                ComparisonPair(baseline, target_id)
                for target_id in target_ids
                if target_id != baseline
            )

        if policy.mode == ComparisonMode.CUSTOM:
            return tuple(
                ComparisonPair(left, right)
                for left, right in policy.custom_pairs
            )

        raise ValidationError("unsupported comparison mode.")
