from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .architecture import PhaseJArchitectureContract
from .contracts import ComparativeStudyDefinition
from .discovery_engine import BehavioralDiscoveryReport
from .hypothesis_engine import ScientificEvidenceReport
from .identity import sha256_json
from .inference_engine import InferenceReport
from .matrix import ExperimentalMatrix
from .ranking_engine import BehavioralRankingReport
from .statistics_engine import ComparativeStatisticsReport


@dataclass(frozen=True, slots=True)
class PhaseJWorkflowRecord:
    study_id: str
    study_sha256: str
    matrix_id: str
    matrix_sha256: str
    statistics_report_sha256: str
    inference_report_sha256: str | None
    ranking_report_sha256: str
    discovery_report_sha256: str
    evidence_report_sha256: str
    architecture_sha256: str

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j8.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "statistics_report_sha256": self.statistics_report_sha256,
            "inference_report_sha256": self.inference_report_sha256,
            "ranking_report_sha256": self.ranking_report_sha256,
            "discovery_report_sha256": self.discovery_report_sha256,
            "evidence_report_sha256": self.evidence_report_sha256,
            "architecture_sha256": self.architecture_sha256,
        }

    @property
    def workflow_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["workflow_sha256"] = self.workflow_sha256
        return payload


class PhaseJWorkflowValidator:
    def validate(
        self,
        *,
        study: ComparativeStudyDefinition,
        matrix: ExperimentalMatrix,
        statistics_report: ComparativeStatisticsReport,
        ranking_report: BehavioralRankingReport,
        discovery_report: BehavioralDiscoveryReport,
        evidence_report: ScientificEvidenceReport,
        inference_report: InferenceReport | None = None,
        architecture: PhaseJArchitectureContract | None = None,
    ) -> PhaseJWorkflowRecord:
        architecture = architecture or PhaseJArchitectureContract()

        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError("study must be ComparativeStudyDefinition.")
        if not isinstance(matrix, ExperimentalMatrix):
            raise ValidationError("matrix must be ExperimentalMatrix.")
        if not isinstance(statistics_report, ComparativeStatisticsReport):
            raise ValidationError(
                "statistics_report must be ComparativeStatisticsReport."
            )
        if not isinstance(ranking_report, BehavioralRankingReport):
            raise ValidationError(
                "ranking_report must be BehavioralRankingReport."
            )
        if not isinstance(discovery_report, BehavioralDiscoveryReport):
            raise ValidationError(
                "discovery_report must be BehavioralDiscoveryReport."
            )
        if not isinstance(evidence_report, ScientificEvidenceReport):
            raise ValidationError(
                "evidence_report must be ScientificEvidenceReport."
            )
        if inference_report is not None and not isinstance(
            inference_report,
            InferenceReport,
        ):
            raise ValidationError(
                "inference_report must be InferenceReport or None."
            )

        study_sha = study.study_sha256
        matrix_sha = matrix.matrix_sha256
        statistics_sha = statistics_report.report_sha256
        ranking_sha = ranking_report.report_sha256
        discovery_sha = discovery_report.report_sha256
        evidence_sha = evidence_report.report_sha256
        inference_sha = (
            None
            if inference_report is None
            else inference_report.report_sha256
        )

        if matrix.study_sha256 != study_sha:
            raise ValidationError("J2/J1 study provenance mismatch.")

        if statistics_report.study_sha256 != study_sha:
            raise ValidationError("J3/J1 study provenance mismatch.")
        if statistics_report.matrix_sha256 != matrix_sha:
            raise ValidationError("J3/J2 matrix provenance mismatch.")

        if ranking_report.study_sha256 != study_sha:
            raise ValidationError("J5/J1 study provenance mismatch.")
        if ranking_report.statistics_report_sha256 != statistics_sha:
            raise ValidationError("J5/J3 provenance mismatch.")

        if inference_report is not None:
            if inference_report.study_sha256 != study_sha:
                raise ValidationError("J4/J1 study provenance mismatch.")
            if inference_report.matrix_sha256 != matrix_sha:
                raise ValidationError("J4/J2 matrix provenance mismatch.")
            if ranking_report.inference_report_sha256 not in (
                None,
                inference_sha,
            ):
                raise ValidationError("J5/J4 provenance mismatch.")

        if discovery_report.study_sha256 != study_sha:
            raise ValidationError("J6/J1 study provenance mismatch.")
        if discovery_report.matrix_sha256 != matrix_sha:
            raise ValidationError("J6/J2 matrix provenance mismatch.")
        if discovery_report.statistics_report_sha256 != statistics_sha:
            raise ValidationError("J6/J3 provenance mismatch.")
        if discovery_report.ranking_report_sha256 != ranking_sha:
            raise ValidationError("J6/J5 provenance mismatch.")

        if evidence_report.study_sha256 != study_sha:
            raise ValidationError("J7/J1 study provenance mismatch.")
        if evidence_report.discovery_report_sha256 != discovery_sha:
            raise ValidationError("J7/J6 provenance mismatch.")
        if evidence_report.ranking_report_sha256 != ranking_sha:
            raise ValidationError("J7/J5 provenance mismatch.")
        if evidence_report.inference_report_sha256 not in (
            None,
            inference_sha,
        ):
            raise ValidationError("J7/J4 provenance mismatch.")

        return PhaseJWorkflowRecord(
            study_id=study.study_id,
            study_sha256=study_sha,
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix_sha,
            statistics_report_sha256=statistics_sha,
            inference_report_sha256=inference_sha,
            ranking_report_sha256=ranking_sha,
            discovery_report_sha256=discovery_sha,
            evidence_report_sha256=evidence_sha,
            architecture_sha256=architecture.architecture_sha256,
        )
