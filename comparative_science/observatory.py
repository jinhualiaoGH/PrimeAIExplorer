from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .architecture import PhaseJArchitectureContract
from .discovery_engine import BehavioralDiscoveryReport
from .hypothesis_engine import ScientificEvidenceReport
from .identity import sha256_json
from .inference_engine import InferenceReport
from .ranking_engine import BehavioralRankingReport
from .statistics_engine import ComparativeStatisticsReport
from .workflow import PhaseJWorkflowRecord


@dataclass(frozen=True, slots=True)
class ComparativeScienceObservatorySnapshot:
    snapshot_id: str
    workflow: PhaseJWorkflowRecord
    architecture: PhaseJArchitectureContract
    statistics_report_sha256: str
    inference_report_sha256: str | None
    ranking_report_sha256: str
    discovery_report_sha256: str
    evidence_report_sha256: str
    target_count: int
    metric_count: int
    ranking_count: int
    pareto_target_count: int
    cluster_count: int
    anomaly_count: int
    triggered_regime_count: int
    hypothesis_count: int
    supported_hypothesis_count: int
    contradicted_hypothesis_count: int
    mixed_hypothesis_count: int
    insufficient_hypothesis_count: int

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j8.0",
            "workflow": self.workflow.to_dict(),
            "architecture": self.architecture.to_dict(),
            "statistics_report_sha256": self.statistics_report_sha256,
            "inference_report_sha256": self.inference_report_sha256,
            "ranking_report_sha256": self.ranking_report_sha256,
            "discovery_report_sha256": self.discovery_report_sha256,
            "evidence_report_sha256": self.evidence_report_sha256,
            "target_count": self.target_count,
            "metric_count": self.metric_count,
            "ranking_count": self.ranking_count,
            "pareto_target_count": self.pareto_target_count,
            "cluster_count": self.cluster_count,
            "anomaly_count": self.anomaly_count,
            "triggered_regime_count": self.triggered_regime_count,
            "hypothesis_count": self.hypothesis_count,
            "supported_hypothesis_count": self.supported_hypothesis_count,
            "contradicted_hypothesis_count": self.contradicted_hypothesis_count,
            "mixed_hypothesis_count": self.mixed_hypothesis_count,
            "insufficient_hypothesis_count": self.insufficient_hypothesis_count,
        }

    @property
    def snapshot_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["snapshot_id"] = self.snapshot_id
        payload["snapshot_sha256"] = self.snapshot_sha256
        return payload


class ComparativeScienceObservatory:
    def build_snapshot(
        self,
        *,
        workflow: PhaseJWorkflowRecord,
        architecture: PhaseJArchitectureContract,
        statistics_report: ComparativeStatisticsReport,
        ranking_report: BehavioralRankingReport,
        discovery_report: BehavioralDiscoveryReport,
        evidence_report: ScientificEvidenceReport,
        inference_report: InferenceReport | None = None,
        snapshot_id: str | None = None,
    ) -> ComparativeScienceObservatorySnapshot:
        statuses = {
            bundle.assessment.status.value
            for bundle in evidence_report.bundles
        }

        def count_status(value: str) -> int:
            return sum(
                1
                for bundle in evidence_report.bundles
                if bundle.assessment.status.value == value
            )

        seed = {
            "workflow_sha256": workflow.workflow_sha256,
            "architecture_sha256": architecture.architecture_sha256,
            "statistics_report_sha256": statistics_report.report_sha256,
            "inference_report_sha256": (
                None
                if inference_report is None
                else inference_report.report_sha256
            ),
            "ranking_report_sha256": ranking_report.report_sha256,
            "discovery_report_sha256": discovery_report.report_sha256,
            "evidence_report_sha256": evidence_report.report_sha256,
        }

        resolved_snapshot_id = (
            snapshot_id.strip()
            if isinstance(snapshot_id, str) and snapshot_id.strip()
            else "OBS-J8-" + sha256_json(seed)[:20].upper()
        )

        return ComparativeScienceObservatorySnapshot(
            snapshot_id=resolved_snapshot_id,
            workflow=workflow,
            architecture=architecture,
            statistics_report_sha256=statistics_report.report_sha256,
            inference_report_sha256=(
                None
                if inference_report is None
                else inference_report.report_sha256
            ),
            ranking_report_sha256=ranking_report.report_sha256,
            discovery_report_sha256=discovery_report.report_sha256,
            evidence_report_sha256=evidence_report.report_sha256,
            target_count=len(ranking_report.profiles),
            metric_count=len(statistics_report.target_metric_summaries),
            ranking_count=len(ranking_report.metric_rankings),
            pareto_target_count=len(ranking_report.pareto_front.target_ids),
            cluster_count=len(discovery_report.clusters),
            anomaly_count=sum(
                1
                for item in discovery_report.anomalies
                if item.anomalous
            ),
            triggered_regime_count=sum(
                1
                for item in discovery_report.regime_transitions
                if item.triggered
            ),
            hypothesis_count=len(evidence_report.bundles),
            supported_hypothesis_count=count_status("supported"),
            contradicted_hypothesis_count=count_status("contradicted"),
            mixed_hypothesis_count=count_status("mixed"),
            insufficient_hypothesis_count=count_status("insufficient"),
        )
