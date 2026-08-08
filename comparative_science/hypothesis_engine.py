from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .discovery_engine import BehavioralDiscoveryReport
from .evidence import assess_evidence
from .hypothesis_builder import (
    evidence_from_discovery,
    hypotheses_from_discovery,
)
from .hypothesis_contracts import (
    EvidenceAssessment,
    EvidenceRecord,
    ScientificHypothesis,
)
from .identity import sha256_json
from .inference_engine import InferenceReport
from .ranking_engine import BehavioralRankingReport


@dataclass(frozen=True, slots=True)
class HypothesisEvidenceBundle:
    hypothesis: ScientificHypothesis
    evidence: tuple[EvidenceRecord, ...]
    assessment: EvidenceAssessment

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis": self.hypothesis.to_dict(),
            "evidence": [
                item.to_dict()
                for item in self.evidence
            ],
            "assessment": self.assessment.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class ScientificEvidenceReport:
    report_id: str
    study_id: str
    study_sha256: str
    discovery_report_sha256: str
    ranking_report_sha256: str
    inference_report_sha256: str | None
    bundles: tuple[HypothesisEvidenceBundle, ...]

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j7.0",
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "discovery_report_sha256":
                self.discovery_report_sha256,
            "ranking_report_sha256":
                self.ranking_report_sha256,
            "inference_report_sha256":
                self.inference_report_sha256,
            "bundles": [
                item.to_dict()
                for item in self.bundles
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


class ScientificHypothesisEngine:
    def build_report(
        self,
        *,
        discovery_report: BehavioralDiscoveryReport,
        ranking_report: BehavioralRankingReport,
        inference_report: InferenceReport | None = None,
        hypotheses: Iterable[ScientificHypothesis] | None = None,
        evidence: Iterable[EvidenceRecord] | None = None,
        minimum_total_strength: float = 0.25,
        decisive_margin: float = 0.15,
        report_id: str | None = None,
    ) -> ScientificEvidenceReport:
        if not isinstance(
            discovery_report,
            BehavioralDiscoveryReport,
        ):
            raise ValidationError(
                "discovery_report must be BehavioralDiscoveryReport."
            )

        if not isinstance(
            ranking_report,
            BehavioralRankingReport,
        ):
            raise ValidationError(
                "ranking_report must be BehavioralRankingReport."
            )

        if (
            discovery_report.ranking_report_sha256
            != ranking_report.report_sha256
        ):
            raise ValidationError(
                "J6/J5 provenance mismatch."
            )

        if inference_report is not None:
            if not isinstance(
                inference_report,
                InferenceReport,
            ):
                raise ValidationError(
                    "inference_report must be InferenceReport."
                )
            if (
                inference_report.study_sha256
                != discovery_report.study_sha256
            ):
                raise ValidationError(
                    "J4/J6 study provenance mismatch."
                )

        resolved_hypotheses = (
            tuple(hypotheses)
            if hypotheses is not None
            else hypotheses_from_discovery(
                discovery_report
            )
        )

        if any(
            not isinstance(item, ScientificHypothesis)
            for item in resolved_hypotheses
        ):
            raise ValidationError(
                "hypotheses must contain ScientificHypothesis values."
            )

        hypothesis_ids = [
            item.hypothesis_id
            for item in resolved_hypotheses
        ]
        if len(hypothesis_ids) != len(set(hypothesis_ids)):
            raise ValidationError(
                "hypothesis IDs must be unique."
            )

        resolved_evidence = (
            tuple(evidence)
            if evidence is not None
            else evidence_from_discovery(
                hypotheses=resolved_hypotheses,
                discovery=discovery_report,
                ranking=ranking_report,
                inference=inference_report,
            )
        )

        if any(
            not isinstance(item, EvidenceRecord)
            for item in resolved_evidence
        ):
            raise ValidationError(
                "evidence must contain EvidenceRecord values."
            )

        known_hypotheses = set(hypothesis_ids)
        for item in resolved_evidence:
            if item.hypothesis_id not in known_hypotheses:
                raise ValidationError(
                    "evidence references an unknown hypothesis."
                )

        grouped: dict[
            str,
            list[EvidenceRecord],
        ] = {
            hypothesis_id: []
            for hypothesis_id in hypothesis_ids
        }

        for item in resolved_evidence:
            grouped[item.hypothesis_id].append(item)

        bundles: list[HypothesisEvidenceBundle] = []

        for hypothesis in resolved_hypotheses:
            records = tuple(
                sorted(
                    grouped[hypothesis.hypothesis_id],
                    key=lambda item: item.evidence_id,
                )
            )

            assessment = assess_evidence(
                hypothesis,
                records,
                minimum_total_strength=minimum_total_strength,
                decisive_margin=decisive_margin,
            )

            bundles.append(
                HypothesisEvidenceBundle(
                    hypothesis=hypothesis,
                    evidence=records,
                    assessment=assessment,
                )
            )

        bundles = sorted(
            bundles,
            key=lambda item:
                item.hypothesis.hypothesis_id,
        )

        seed = {
            "discovery_report_sha256":
                discovery_report.report_sha256,
            "ranking_report_sha256":
                ranking_report.report_sha256,
            "inference_report_sha256":
                (
                    None
                    if inference_report is None
                    else inference_report.report_sha256
                ),
            "hypothesis_sha256": sorted(
                item.hypothesis_sha256
                for item in resolved_hypotheses
            ),
            "evidence_sha256": sorted(
                item.evidence_sha256
                for item in resolved_evidence
            ),
            "minimum_total_strength":
                float(minimum_total_strength),
            "decisive_margin":
                float(decisive_margin),
        }

        resolved_report_id = (
            report_id.strip()
            if isinstance(report_id, str)
            and report_id.strip()
            else (
                "EVIDENCE-"
                + sha256_json(seed)[:20].upper()
            )
        )

        return ScientificEvidenceReport(
            report_id=resolved_report_id,
            study_id=discovery_report.study_id,
            study_sha256=discovery_report.study_sha256,
            discovery_report_sha256=(
                discovery_report.report_sha256
            ),
            ranking_report_sha256=(
                ranking_report.report_sha256
            ),
            inference_report_sha256=(
                None
                if inference_report is None
                else inference_report.report_sha256
            ),
            bundles=tuple(bundles),
        )
