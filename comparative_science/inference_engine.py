from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .comparisons import PairwiseMetricComparison
from .contracts import ComparativeStudyDefinition
from .effects import (
    EffectSize,
    cohens_d,
    paired_standardized_mean_difference,
)
from .hypothesis import (
    HypothesisTestResult,
    holm_bonferroni,
    paired_z_approximation,
    welch_z_approximation,
)
from .identity import sha256_json
from .matrix import ExperimentalMatrix
from .observations import CellMetricObservation
from .uncertainty import BootstrapSummary, bootstrap_mean


@dataclass(frozen=True, slots=True)
class TargetMetricInference:
    target_id: str
    metric_id: str
    bootstrap: BootstrapSummary

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "metric_id": self.metric_id,
            "bootstrap": self.bootstrap.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class PairwiseInference:
    left_target_id: str
    right_target_id: str
    metric_id: str
    effect_size: EffectSize
    hypothesis_test: HypothesisTestResult
    adjusted_p_value: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "left_target_id": self.left_target_id,
            "right_target_id": self.right_target_id,
            "metric_id": self.metric_id,
            "effect_size": self.effect_size.to_dict(),
            "hypothesis_test": self.hypothesis_test.to_dict(),
            "adjusted_p_value": self.adjusted_p_value,
        }


@dataclass(frozen=True, slots=True)
class InferenceReport:
    report_id: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    target_metric_inference: tuple[TargetMetricInference, ...]
    pairwise_inference: tuple[PairwiseInference, ...]
    alpha: float
    confidence_level: float
    paired: bool

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j4.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "target_metric_inference": [
                item.to_dict()
                for item in self.target_metric_inference
            ],
            "pairwise_inference": [
                item.to_dict()
                for item in self.pairwise_inference
            ],
            "alpha": self.alpha,
            "confidence_level": self.confidence_level,
            "paired": self.paired,
        }

    @property
    def report_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["report_id"] = self.report_id
        payload["report_sha256"] = self.report_sha256
        return payload


class StatisticalInferenceEngine:
    def build_report(
        self,
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        observations: Iterable[CellMetricObservation],
        alpha: float = 0.05,
        confidence_level: float = 0.95,
        bootstrap_resamples: int = 2000,
        paired: bool = True,
        report_id: str | None = None,
    ) -> InferenceReport:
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
                "matrix does not belong to supplied study."
            )
        if not (0.0 < alpha < 1.0):
            raise ValidationError("alpha must be between 0 and 1.")
        if not (0.0 < confidence_level < 1.0):
            raise ValidationError(
                "confidence_level must be between 0 and 1."
            )

        observations = tuple(observations)
        self._validate_observations(
            study=study,
            matrix=matrix,
            observations=observations,
        )

        grouped = self._group_values(observations)

        target_results: list[TargetMetricInference] = []
        for target_id in matrix.target_ids:
            for metric in study.metrics:
                key = (target_id, metric.metric_id)
                values = grouped.get(key, ())
                if not values:
                    continue
                target_results.append(
                    TargetMetricInference(
                        target_id=target_id,
                        metric_id=metric.metric_id,
                        bootstrap=bootstrap_mean(
                            values,
                            resamples=bootstrap_resamples,
                            confidence_level=confidence_level,
                        ),
                    )
                )

        pair_results: list[PairwiseInference] = []

        for pair in matrix.comparison_pairs:
            for metric in study.metrics:
                left_values = grouped.get(
                    (pair.left_target_id, metric.metric_id),
                    (),
                )
                right_values = grouped.get(
                    (pair.right_target_id, metric.metric_id),
                    (),
                )
                if not left_values or not right_values:
                    continue

                if paired:
                    left_aligned, right_aligned = self._paired_values(
                        observations,
                        left_target_id=pair.left_target_id,
                        right_target_id=pair.right_target_id,
                        metric_id=metric.metric_id,
                    )
                    effect = paired_standardized_mean_difference(
                        left_aligned,
                        right_aligned,
                    )
                    test = paired_z_approximation(
                        left_aligned,
                        right_aligned,
                        alpha=alpha,
                    )
                else:
                    effect = cohens_d(
                        left_values,
                        right_values,
                    )
                    test = welch_z_approximation(
                        left_values,
                        right_values,
                        alpha=alpha,
                    )

                pair_results.append(
                    PairwiseInference(
                        left_target_id=pair.left_target_id,
                        right_target_id=pair.right_target_id,
                        metric_id=metric.metric_id,
                        effect_size=effect,
                        hypothesis_test=test,
                    )
                )

        adjusted = holm_bonferroni(
            [
                item.hypothesis_test.p_value
                for item in pair_results
            ]
        )

        pair_results = [
            PairwiseInference(
                left_target_id=item.left_target_id,
                right_target_id=item.right_target_id,
                metric_id=item.metric_id,
                effect_size=item.effect_size,
                hypothesis_test=item.hypothesis_test,
                adjusted_p_value=adjusted[index],
            )
            for index, item in enumerate(pair_results)
        ]

        target_results = sorted(
            target_results,
            key=lambda item: (
                item.target_id,
                item.metric_id,
            ),
        )
        pair_results = sorted(
            pair_results,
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
            "alpha": alpha,
            "confidence_level": confidence_level,
            "bootstrap_resamples": bootstrap_resamples,
            "paired": paired,
        }

        resolved_report_id = (
            report_id.strip()
            if isinstance(report_id, str)
            and report_id.strip()
            else "INFER-" + sha256_json(seed)[:20].upper()
        )

        return InferenceReport(
            report_id=resolved_report_id,
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix.matrix_sha256,
            target_metric_inference=tuple(target_results),
            pairwise_inference=tuple(pair_results),
            alpha=float(alpha),
            confidence_level=float(confidence_level),
            paired=bool(paired),
        )

    @staticmethod
    def _group_values(
        observations: tuple[CellMetricObservation, ...],
    ) -> dict[tuple[str, str], tuple[float, ...]]:
        temp: dict[tuple[str, str], list[float]] = {}
        for item in observations:
            temp.setdefault(
                (item.target_id, item.metric_id),
                [],
            ).append(item.value)

        return {
            key: tuple(values)
            for key, values in temp.items()
        }

    @staticmethod
    def _paired_values(
        observations: tuple[CellMetricObservation, ...],
        *,
        left_target_id: str,
        right_target_id: str,
        metric_id: str,
    ) -> tuple[tuple[float, ...], tuple[float, ...]]:
        by_key: dict[
            tuple[str, int],
            dict[str, float],
        ] = {}

        for item in observations:
            if item.metric_id != metric_id:
                continue
            if item.target_id not in (
                left_target_id,
                right_target_id,
            ):
                continue

            coordinate_key = sha256_json(
                {"coordinate": dict(item.coordinate)}
            )
            key = (
                coordinate_key,
                item.repetition,
            )

            by_key.setdefault(
                key,
                {},
            )[item.target_id] = item.value

        aligned = [
            values
            for _, values in sorted(by_key.items())
            if left_target_id in values
            and right_target_id in values
        ]

        if len(aligned) < 2:
            raise ValidationError(
                "paired inference requires at least two aligned observation pairs."
            )

        left = tuple(
            values[left_target_id]
            for values in aligned
        )
        right = tuple(
            values[right_target_id]
            for values in aligned
        )
        return left, right

    @staticmethod
    def _validate_observations(
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        observations: tuple[CellMetricObservation, ...],
    ) -> None:
        if not observations:
            raise ValidationError(
                "statistical inference requires observations."
            )

        cell_map = {
            cell.cell_id: cell
            for cell in matrix.cells
        }
        metric_ids = {
            metric.metric_id
            for metric in study.metrics
        }

        seen_ids: set[str] = set()
        seen_semantic: set[tuple[str, str]] = set()

        for item in observations:
            if not isinstance(item, CellMetricObservation):
                raise ValidationError(
                    "observations must contain CellMetricObservation values."
                )
            if item.observation_id in seen_ids:
                raise ValidationError(
                    "observation IDs must be unique."
                )
            seen_ids.add(item.observation_id)

            if item.study_sha256 != study.study_sha256:
                raise ValidationError(
                    "observation study identity mismatch."
                )
            if item.matrix_sha256 != matrix.matrix_sha256:
                raise ValidationError(
                    "observation matrix identity mismatch."
                )

            cell = cell_map.get(item.cell_id)
            if cell is None:
                raise ValidationError(
                    "observation references unknown matrix cell."
                )
            if item.target_id != cell.target.target_id:
                raise ValidationError(
                    "observation target does not match matrix cell."
                )
            if item.repetition != cell.repetition:
                raise ValidationError(
                    "observation repetition does not match matrix cell."
                )
            if dict(item.coordinate) != cell.coordinate.to_dict():
                raise ValidationError(
                    "observation coordinate does not match matrix cell."
                )
            if item.metric_id not in metric_ids:
                raise ValidationError(
                    "observation metric is not declared by study."
                )

            semantic_key = (
                item.cell_id,
                item.metric_id,
            )
            if semantic_key in seen_semantic:
                raise ValidationError(
                    "duplicate metric observation for matrix cell."
                )
            seen_semantic.add(semantic_key)
