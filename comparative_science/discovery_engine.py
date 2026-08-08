from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .contracts import ComparativeStudyDefinition, MetricDirection
from .discovery_contracts import (
    AnomalyRecord,
    BehavioralCluster,
    BehavioralFeatureVector,
    DiscoveryPolicy,
    RegimeTransition,
)
from .discovery_math import (
    build_behavioral_clusters,
    normalize_feature_vectors,
    score_anomalies,
)
from .identity import sha256_json
from .matrix import ExperimentalMatrix
from .observations import CellMetricObservation
from .ranking_engine import BehavioralRankingReport
from .regime import detect_regime_transitions
from .statistics_engine import ComparativeStatisticsReport


@dataclass(frozen=True, slots=True)
class BehavioralDiscoveryReport:
    report_id: str
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    statistics_report_sha256: str
    ranking_report_sha256: str
    policy: DiscoveryPolicy
    feature_vectors: tuple[BehavioralFeatureVector, ...]
    clusters: tuple[BehavioralCluster, ...]
    anomalies: tuple[AnomalyRecord, ...]
    regime_transitions: tuple[RegimeTransition, ...]

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j6.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "statistics_report_sha256":
                self.statistics_report_sha256,
            "ranking_report_sha256":
                self.ranking_report_sha256,
            "policy":
                self.policy.to_dict(),
            "feature_vectors": [
                item.to_dict()
                for item in self.feature_vectors
            ],
            "clusters": [
                item.to_dict()
                for item in self.clusters
            ],
            "anomalies": [
                item.to_dict()
                for item in self.anomalies
            ],
            "regime_transitions": [
                item.to_dict()
                for item in self.regime_transitions
            ],
        }

    @property
    def report_sha256(self) -> str:
        return sha256_json(
            self.identity_payload()
        )

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["report_id"] = self.report_id
        payload["report_sha256"] = self.report_sha256
        return payload


class BehavioralDiscoveryEngine:
    def build_report(
        self,
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        observations: Iterable[CellMetricObservation],
        statistics_report: ComparativeStatisticsReport,
        ranking_report: BehavioralRankingReport,
        policy: DiscoveryPolicy | None = None,
        report_id: str | None = None,
    ) -> BehavioralDiscoveryReport:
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
        if not isinstance(
            statistics_report,
            ComparativeStatisticsReport,
        ):
            raise ValidationError(
                "statistics_report must be ComparativeStatisticsReport."
            )
        if statistics_report.study_sha256 != study.study_sha256:
            raise ValidationError(
                "statistics report does not belong to supplied study."
            )
        if statistics_report.matrix_sha256 != matrix.matrix_sha256:
            raise ValidationError(
                "statistics report does not belong to supplied matrix."
            )
        if not isinstance(
            ranking_report,
            BehavioralRankingReport,
        ):
            raise ValidationError(
                "ranking_report must be BehavioralRankingReport."
            )
        if ranking_report.study_sha256 != study.study_sha256:
            raise ValidationError(
                "ranking report does not belong to supplied study."
            )
        if (
            ranking_report.statistics_report_sha256
            != statistics_report.report_sha256
        ):
            raise ValidationError(
                "ranking report provenance does not match statistics report."
            )

        resolved_policy = policy or DiscoveryPolicy()
        observations = tuple(observations)

        self._validate_observations(
            study=study,
            matrix=matrix,
            observations=observations,
        )

        directions = {
            metric.metric_id: metric.direction
            for metric in study.metrics
        }

        target_values: dict[str, dict[str, float]] = {}

        for item in statistics_report.target_metric_summaries:
            direction = directions.get(item.metric_id)
            if direction is None:
                raise ValidationError(
                    "statistics report contains undeclared metric."
                )
            if direction == MetricDirection.DESCRIPTIVE:
                continue

            target_values.setdefault(
                item.target_id,
                {},
            )[item.metric_id] = item.summary.mean

        expected_metrics = {
            metric.metric_id
            for metric in study.metrics
            if metric.direction != MetricDirection.DESCRIPTIVE
        }

        if not target_values:
            raise ValidationError(
                "J6 requires at least one ranked metric."
            )

        for target in study.targets:
            values = target_values.get(target.target_id)
            if values is None:
                raise ValidationError(
                    "statistics report is missing a study target."
                )
            if set(values) != expected_metrics:
                raise ValidationError(
                    "statistics report has an incomplete target metric signature."
                )

        vectors = normalize_feature_vectors(
            target_values
        )

        clusters = build_behavioral_clusters(
            vectors,
            distance_threshold=(
                resolved_policy.cluster_distance_threshold
            ),
        )

        anomalies = score_anomalies(
            vectors,
            z_threshold=(
                resolved_policy.anomaly_z_threshold
            ),
        )

        regime_transitions: tuple[
            RegimeTransition,
            ...
        ] = ()

        axis_id = resolved_policy.primary_axis_id
        if axis_id is not None:
            regime_transitions = detect_regime_transitions(
                study=study,
                matrix=matrix,
                observations=observations,
                axis_id=axis_id,
                threshold=(
                    resolved_policy.regime_change_threshold
                ),
            )

        seed = {
            "study_sha256": study.study_sha256,
            "matrix_sha256": matrix.matrix_sha256,
            "statistics_report_sha256":
                statistics_report.report_sha256,
            "ranking_report_sha256":
                ranking_report.report_sha256,
            "observation_sha256": sorted(
                item.observation_sha256
                for item in observations
            ),
            "policy": resolved_policy.to_dict(),
        }

        resolved_report_id = (
            report_id.strip()
            if isinstance(report_id, str)
            and report_id.strip()
            else (
                "DISCOVERY-"
                + sha256_json(seed)[:20].upper()
            )
        )

        return BehavioralDiscoveryReport(
            report_id=resolved_report_id,
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix.matrix_sha256,
            statistics_report_sha256=(
                statistics_report.report_sha256
            ),
            ranking_report_sha256=(
                ranking_report.report_sha256
            ),
            policy=resolved_policy,
            feature_vectors=vectors,
            clusters=clusters,
            anomalies=anomalies,
            regime_transitions=regime_transitions,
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
                "behavioral discovery requires observations."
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
            if not isinstance(
                item,
                CellMetricObservation,
            ):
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
            seen_semantic.add(
                semantic_key
            )
