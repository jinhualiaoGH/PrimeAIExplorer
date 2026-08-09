from __future__ import annotations

from comparative_science import (
    ScientificEvidenceReport,
    ScientificHypothesisEngine,
)
from kernel.exceptions import ValidationError

from .analysis_contracts import (
    HypothesisEvidenceStageResult,
)


class FrozenJ7HypothesisEvidenceStage:
    """Concrete K6 adapter for the frozen Phase J7 evidence engine.

    K6 owns orchestration. J7 retains ownership of scientific
    hypothesis construction, evidence construction, assessment,
    provenance validation, and report identity.
    """

    def __init__(
        self,
        *,
        minimum_total_strength: float = 0.25,
        decisive_margin: float = 0.15,
    ) -> None:
        self.minimum_total_strength = float(
            minimum_total_strength
        )
        self.decisive_margin = float(
            decisive_margin
        )

        if self.minimum_total_strength < 0.0:
            raise ValidationError(
                "minimum_total_strength must be non-negative."
            )

        if self.decisive_margin < 0.0:
            raise ValidationError(
                "decisive_margin must be non-negative."
            )

    def build(
        self,
        *,
        study,
        matrix,
        observations,
        statistics_report,
        inference_report,
        ranking_report,
        discovery_report,
    ) -> HypothesisEvidenceStageResult:
        # study, matrix, observations, and statistics_report are
        # deliberately accepted because they are part of the stable
        # K6 stage protocol. Frozen J7 consumes the validated J4-J6
        # provenance chain directly.
        del study
        del matrix
        del observations
        del statistics_report

        report = ScientificHypothesisEngine().build_report(
            discovery_report=discovery_report,
            ranking_report=ranking_report,
            inference_report=inference_report,
            minimum_total_strength=(
                self.minimum_total_strength
            ),
            decisive_margin=self.decisive_margin,
        )

        if not isinstance(
            report,
            ScientificEvidenceReport,
        ):
            raise ValidationError(
                "J7 engine must return ScientificEvidenceReport."
            )

        return HypothesisEvidenceStageResult(
            report_sha256=report.report_sha256,
            payload=report,
        )
