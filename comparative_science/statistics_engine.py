from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .comparisons import (
    PairwiseMetricComparison,
    compare_means,
)
from .contracts import (
    ComparativeStudyDefinition,
    MetricDirection,
)
from .identity import sha256_json
from .matrix import ExperimentalMatrix
from .observations import CellMetricObservation
from .statistics import (
    TargetMetricSummary,
    summarize,
)


@dataclass(frozen=True, slots=True)
class ComparativeStatisticsReport:
    report_id: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    observation_count: int
    target_metric_summaries: tuple[TargetMetricSummary, ...]
    pairwise_comparisons: tuple[PairwiseMetricComparison, ...]

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j3.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "observation_count": self.observation_count,
            "target_metric_summaries": [
                item.to_dict()
                for item in self.target_metric_summaries
            ],
            "pairwise_comparisons": [
                item.to_dict()
                for item in self.pairwise_comparisons
            ],
        }

    @property
    def report_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["report_id"] = self.report_id
        payload["report_sha256"] = self.report_sha256
        return payload


class ComparativeStatisticsEngine:
    def build_report(
        self,
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        observations: Iterable[CellMetricObservation],
        report_id: str | None = None,
        tie_tolerance: float = 0.0,
    ) -> ComparativeStatisticsReport:
        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError(
                "study must be ComparativeStudyDefinition."
            )
        if not isinstance(matrix, ExperimentalMatrix):
            raise ValidationError(
                "matrix must be ExperimentalMatrix."
            )
        if matrix.study_sha256 != study.study_sha256:
            raise ValidationError(
                "matrix does not belong to the supplied study."
            )

        observations = tuple(observations)
        self._validate_observations(
            study=study,
            matrix=matrix,
            observations=observations,
        )

        metric_direction = {
            item.metric_id: item.direction
            for item in study.metrics
        }

        grouped: dict[tuple[str, str], list[float]] = {}

        for observation in observations:
            grouped.setdefault(
                (
                    observation.target_id,
                    observation.metric_id,
                ),
                [],
            ).append(observation.value)

        summaries: list[TargetMetricSummary] = []

        for target in matrix.target_ids:
            for metric in study.metrics:
                key = (target, metric.metric_id)
                values = grouped.get(key, [])
                if not values:
                    continue
                summaries.append(
                    TargetMetricSummary(
                        target_id=target,
                        metric_id=metric.metric_id,
                        direction=metric.direction,
                        summary=summarize(values),
                    )
                )

        summary_map = {
            (item.target_id, item.metric_id): item
            for item in summaries
        }

        comparisons: list[PairwiseMetricComparison] = []

        for pair in matrix.comparison_pairs:
            for metric in study.metrics:
                left = summary_map.get(
                    (pair.left_target_id, metric.metric_id)
                )
                right = summary_map.get(
                    (pair.right_target_id, metric.metric_id)
                )

                if left is None or right is None:
                    continue

                comparisons.append(
                    compare_means(
                        left_target_id=pair.left_target_id,
                        right_target_id=pair.right_target_id,
                        metric_id=metric.metric_id,
                        direction=metric.direction,
                        left_mean=left.summary.mean,
                        right_mean=right.summary.mean,
                        tie_tolerance=tie_tolerance,
                    )
                )

        summaries = sorted(
            summaries,
            key=lambda item: (
                item.target_id,
                item.metric_id,
            ),
        )
        comparisons = sorted(
            comparisons,
            key=lambda item: (
                item.left_target_id,
                item.right_target_id,
                item.metric_id,
            ),
        )

        seed = {
            "study_sha256": study.study_sha256,
            "matrix_sha256": matrix.matrix_sha256,
            "observation_sha256": sorted(
                item.observation_sha256
                for item in observations
            ),
        }

        resolved_report_id = (
            report_id.strip()
            if isinstance(report_id, str)
            and report_id.strip()
            else "REPORT-" + sha256_json(seed)[:20].upper()
        )

        return ComparativeStatisticsReport(
            report_id=resolved_report_id,
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix.matrix_sha256,
            observation_count=len(observations),
            target_metric_summaries=tuple(summaries),
            pairwise_comparisons=tuple(comparisons),
        )

    @staticmethod
    def _validate_observations(
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        observations: tuple[CellMetricObservation, ...],
    ) -> None:
        if not observations:
            raise ValidationError(
                "comparative statistics require observations."
            )

        cell_map = {
            cell.cell_id: cell
            for cell in matrix.cells
        }
        metric_ids = {
            metric.metric_id
            for metric in study.metrics
        }

        observation_ids: set[str] = set()
        semantic_keys: set[
            tuple[str, str, int]
        ] = set()

        for observation in observations:
            if not isinstance(
                observation,
                CellMetricObservation,
            ):
                raise ValidationError(
                    "observations must contain CellMetricObservation values."
                )

            if observation.observation_id in observation_ids:
                raise ValidationError(
                    "observation IDs must be unique."
                )
            observation_ids.add(
                observation.observation_id
            )

            if observation.study_sha256 != study.study_sha256:
                raise ValidationError(
                    "observation study identity mismatch."
                )
            if observation.matrix_sha256 != matrix.matrix_sha256:
                raise ValidationError(
                    "observation matrix identity mismatch."
                )

            cell = cell_map.get(observation.cell_id)
            if cell is None:
                raise ValidationError(
                    "observation references an unknown matrix cell."
                )

            if observation.target_id != cell.target.target_id:
                raise ValidationError(
                    "observation target does not match matrix cell."
                )

            if observation.repetition != cell.repetition:
                raise ValidationError(
                    "observation repetition does not match matrix cell."
                )

            if dict(observation.coordinate) != cell.coordinate.to_dict():
                raise ValidationError(
                    "observation coordinate does not match matrix cell."
                )

            if observation.metric_id not in metric_ids:
                raise ValidationError(
                    "observation metric is not declared by the study."
                )

            key = (
                observation.cell_id,
                observation.metric_id,
                observation.repetition,
            )
            if key in semantic_keys:
                raise ValidationError(
                    "duplicate metric observation for matrix cell."
                )
            semantic_keys.add(key)
