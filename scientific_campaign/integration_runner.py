from __future__ import annotations

from kernel.exceptions import ValidationError

from .analysis_contracts import CampaignComparativeAnalysisResult
from .architecture_freeze import (
    build_phase_k_architecture_manifest,
)
from .contracts import ScientificCampaignDefinition
from .integration_contracts import PhaseKIntegrationResult
from .integration_validation import validate_k8_integration_chain
from .observation_adapter import CampaignObservationBatch
from .publication_artifacts import build_publication_bundle
from .result_contracts import ScientificCampaignResult
from .result_synthesis import ScientificCampaignResultSynthesizer
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


class PhaseKIntegrationRunner:
    def run(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        graph: CampaignRunGraph,
        state: CampaignStateSnapshot,
        observation_batch: CampaignObservationBatch,
        analysis_result: CampaignComparativeAnalysisResult,
    ) -> PhaseKIntegrationResult:
        if not isinstance(campaign, ScientificCampaignDefinition):
            raise ValidationError(
                "campaign must be ScientificCampaignDefinition."
            )
        if not isinstance(graph, CampaignRunGraph):
            raise ValidationError(
                "graph must be CampaignRunGraph."
            )
        if not isinstance(state, CampaignStateSnapshot):
            raise ValidationError(
                "state must be CampaignStateSnapshot."
            )
        if not isinstance(observation_batch, CampaignObservationBatch):
            raise ValidationError(
                "observation_batch must be CampaignObservationBatch."
            )
        if not isinstance(
            analysis_result,
            CampaignComparativeAnalysisResult,
        ):
            raise ValidationError(
                "analysis_result must be CampaignComparativeAnalysisResult."
            )

        scientific_result = (
            ScientificCampaignResultSynthesizer().synthesize(
                campaign=campaign,
                graph=graph,
                state=state,
                observation_batch=observation_batch,
                analysis_result=analysis_result,
            )
        )

        if not isinstance(
            scientific_result,
            ScientificCampaignResult,
        ):
            raise ValidationError(
                "K7 synthesizer must return ScientificCampaignResult."
            )

        validate_k8_integration_chain(
            campaign=campaign,
            graph=graph,
            state=state,
            observation_batch=observation_batch,
            analysis_result=analysis_result,
            scientific_result=scientific_result,
        )

        bundle = build_publication_bundle(
            scientific_result
        )

        manifest = build_phase_k_architecture_manifest()

        return PhaseKIntegrationResult(
            campaign_sha256=scientific_result.campaign_sha256,
            graph_sha256=scientific_result.graph_sha256,
            state_sha256=scientific_result.state_sha256,
            observation_batch_sha256=(
                scientific_result.observation_batch_sha256
            ),
            analysis_pipeline_sha256=(
                scientific_result.analysis_pipeline_sha256
            ),
            scientific_result_sha256=(
                scientific_result.result_sha256
            ),
            publication_bundle_sha256=(
                bundle.bundle_sha256
            ),
            architecture_manifest_sha256=(
                manifest.manifest_sha256
            ),
            publication_artifact_shas=tuple(
                (
                    artifact.name,
                    artifact.sha256,
                )
                for artifact in bundle.artifacts
            ),
        )
