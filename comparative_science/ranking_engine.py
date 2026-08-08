from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .contracts import ComparativeStudyDefinition, MetricDirection
from .identity import sha256_json
from .inference_engine import InferenceReport
from .pareto import ParetoFront, build_pareto_front
from .ranking_contracts import (
    MetricRankEntry,
    MetricRanking,
    RankingMethod,
    RankingPolicy,
)
from .statistics_engine import ComparativeStatisticsReport


@dataclass(frozen=True, slots=True)
class ModelRankingProfile:
    target_id: str
    metric_ranks: tuple[tuple[str, int], ...]
    pareto_optimal: bool
    dominates: tuple[str, ...]
    dominated_by: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_id": self.target_id,
            "metric_ranks": [
                [metric_id, rank]
                for metric_id, rank in self.metric_ranks
            ],
            "pareto_optimal": self.pareto_optimal,
            "dominates": list(self.dominates),
            "dominated_by": list(self.dominated_by),
        }


@dataclass(frozen=True, slots=True)
class BehavioralRankingReport:
    report_id: str
    study_id: str
    study_sha256: str
    statistics_report_sha256: str
    inference_report_sha256: str | None
    policy: RankingPolicy
    metric_rankings: tuple[MetricRanking, ...]
    pareto_front: ParetoFront
    profiles: tuple[ModelRankingProfile, ...]

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j5.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "statistics_report_sha256": self.statistics_report_sha256,
            "inference_report_sha256": self.inference_report_sha256,
            "policy": self.policy.to_dict(),
            "metric_rankings": [
                item.to_dict()
                for item in self.metric_rankings
            ],
            "pareto_front": self.pareto_front.to_dict(),
            "profiles": [
                item.to_dict()
                for item in self.profiles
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


class BehavioralRankingEngine:
    def build_report(
        self,
        *,
        study: ComparativeStudyDefinition,
        statistics_report: ComparativeStatisticsReport,
        inference_report: InferenceReport | None = None,
        policy: RankingPolicy | None = None,
        report_id: str | None = None,
    ) -> BehavioralRankingReport:
        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError(
                "study must be ComparativeStudyDefinition."
            )
        if not isinstance(statistics_report, ComparativeStatisticsReport):
            raise ValidationError(
                "statistics_report must be ComparativeStatisticsReport."
            )
        if statistics_report.study_sha256 != study.study_sha256:
            raise ValidationError(
                "statistics report does not belong to supplied study."
            )

        resolved_policy = policy or RankingPolicy()

        if (
            resolved_policy.method == RankingMethod.SIGNIFICANCE_AWARE
            and inference_report is None
        ):
            raise ValidationError(
                "significance-aware ranking requires inference_report."
            )

        if inference_report is not None:
            if not isinstance(inference_report, InferenceReport):
                raise ValidationError(
                    "inference_report must be InferenceReport."
                )
            if inference_report.study_sha256 != study.study_sha256:
                raise ValidationError(
                    "inference report does not belong to supplied study."
                )

        directions = {
            metric.metric_id: metric.direction
            for metric in study.metrics
        }

        target_values: dict[str, dict[str, float]] = {}
        for item in statistics_report.target_metric_summaries:
            target_values.setdefault(item.target_id, {})[
                item.metric_id
            ] = item.summary.mean

        metric_rankings = tuple(
            self._rank_metric(
                metric_id=metric.metric_id,
                direction=metric.direction,
                values={
                    target_id: metrics[metric.metric_id]
                    for target_id, metrics in target_values.items()
                    if metric.metric_id in metrics
                },
                tolerance=resolved_policy.tie_tolerance,
            )
            for metric in study.metrics
            if metric.direction != MetricDirection.DESCRIPTIVE
        )

        pareto = build_pareto_front(
            target_values=target_values,
            directions=directions,
            tolerance=resolved_policy.tie_tolerance,
        )

        profiles = self._profiles(
            target_ids=tuple(sorted(target_values)),
            rankings=metric_rankings,
            pareto=pareto,
        )

        seed = {
            "study_sha256": study.study_sha256,
            "statistics_report_sha256": statistics_report.report_sha256,
            "inference_report_sha256": (
                None
                if inference_report is None
                else inference_report.report_sha256
            ),
            "policy": resolved_policy.to_dict(),
        }

        resolved_report_id = (
            report_id.strip()
            if isinstance(report_id, str) and report_id.strip()
            else "RANK-" + sha256_json(seed)[:20].upper()
        )

        return BehavioralRankingReport(
            report_id=resolved_report_id,
            study_id=study.study_id,
            study_sha256=study.study_sha256,
            statistics_report_sha256=statistics_report.report_sha256,
            inference_report_sha256=(
                None
                if inference_report is None
                else inference_report.report_sha256
            ),
            policy=resolved_policy,
            metric_rankings=metric_rankings,
            pareto_front=pareto,
            profiles=profiles,
        )

    @staticmethod
    def _rank_metric(
        *,
        metric_id: str,
        direction: MetricDirection,
        values: Mapping[str, float],
        tolerance: float,
    ) -> MetricRanking:
        if not values:
            raise ValidationError(
                f"no values available for metric: {metric_id}"
            )

        reverse = direction == MetricDirection.HIGHER_IS_BETTER

        ordered = sorted(
            values.items(),
            key=lambda item: (
                -item[1] if reverse else item[1],
                item[0],
            ),
        )

        entries: list[MetricRankEntry] = []
        current_rank = 0
        previous_value: float | None = None
        tied_targets: set[str] = set()

        for index, (target_id, value) in enumerate(ordered, start=1):
            if previous_value is None or abs(value - previous_value) > tolerance:
                current_rank = index
            else:
                tied_targets.add(target_id)
                tied_targets.add(ordered[index - 2][0])

            entries.append(
                MetricRankEntry(
                    target_id=target_id,
                    metric_id=metric_id,
                    direction=direction,
                    value=value,
                    rank=current_rank,
                    tied=False,
                )
            )
            previous_value = value

        entries = [
            MetricRankEntry(
                target_id=item.target_id,
                metric_id=item.metric_id,
                direction=item.direction,
                value=item.value,
                rank=item.rank,
                tied=item.target_id in tied_targets,
            )
            for item in entries
        ]

        return MetricRanking(
            metric_id=metric_id,
            direction=direction,
            entries=tuple(entries),
        )

    @staticmethod
    def _profiles(
        *,
        target_ids: tuple[str, ...],
        rankings: tuple[MetricRanking, ...],
        pareto: ParetoFront,
    ) -> tuple[ModelRankingProfile, ...]:
        rank_map: dict[str, list[tuple[str, int]]] = {
            target_id: []
            for target_id in target_ids
        }

        for ranking in rankings:
            for entry in ranking.entries:
                rank_map[entry.target_id].append(
                    (ranking.metric_id, entry.rank)
                )

        dominates: dict[str, set[str]] = {
            target_id: set()
            for target_id in target_ids
        }
        dominated_by: dict[str, set[str]] = {
            target_id: set()
            for target_id in target_ids
        }

        for relation in pareto.dominance_relations:
            dominates[relation.dominator_target_id].add(
                relation.dominated_target_id
            )
            dominated_by[relation.dominated_target_id].add(
                relation.dominator_target_id
            )

        pareto_ids = set(pareto.target_ids)

        return tuple(
            ModelRankingProfile(
                target_id=target_id,
                metric_ranks=tuple(sorted(rank_map[target_id])),
                pareto_optimal=(target_id in pareto_ids),
                dominates=tuple(sorted(dominates[target_id])),
                dominated_by=tuple(sorted(dominated_by[target_id])),
            )
            for target_id in target_ids
        )
