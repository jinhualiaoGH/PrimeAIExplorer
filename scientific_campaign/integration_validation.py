from __future__ import annotations

from kernel.exceptions import ValidationError

from .analysis_contracts import CampaignComparativeAnalysisResult
from .contracts import ScientificCampaignDefinition
from .identity import campaign_sha256
from .observation_adapter import CampaignObservationBatch
from .result_contracts import ScientificCampaignResult
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


def validate_k8_integration_chain(
    *,
    campaign: ScientificCampaignDefinition,
    graph: CampaignRunGraph,
    state: CampaignStateSnapshot,
    observation_batch: CampaignObservationBatch,
    analysis_result: CampaignComparativeAnalysisResult,
    scientific_result: ScientificCampaignResult,
) -> None:
    expected_campaign_sha = campaign_sha256(campaign)

    checks = (
        (
            "K2 campaign SHA",
            graph.campaign_sha256,
            expected_campaign_sha,
        ),
        (
            "K4 campaign SHA",
            state.campaign_sha256,
            expected_campaign_sha,
        ),
        (
            "K5 campaign SHA",
            observation_batch.campaign_sha256,
            expected_campaign_sha,
        ),
        (
            "K6 campaign SHA",
            analysis_result.campaign_sha256,
            expected_campaign_sha,
        ),
        (
            "K7 campaign SHA",
            scientific_result.campaign_sha256,
            expected_campaign_sha,
        ),
        (
            "K4 graph SHA",
            state.graph_sha256,
            graph.graph_sha256,
        ),
        (
            "K5 graph SHA",
            observation_batch.graph_sha256,
            graph.graph_sha256,
        ),
        (
            "K6 graph SHA",
            analysis_result.graph_sha256,
            graph.graph_sha256,
        ),
        (
            "K7 graph SHA",
            scientific_result.graph_sha256,
            graph.graph_sha256,
        ),
        (
            "K5 state SHA",
            observation_batch.state_sha256,
            state.state_sha256,
        ),
        (
            "K6 state SHA",
            analysis_result.state_sha256,
            state.state_sha256,
        ),
        (
            "K7 state SHA",
            scientific_result.state_sha256,
            state.state_sha256,
        ),
        (
            "K7/K6 pipeline SHA",
            scientific_result.analysis_pipeline_sha256,
            analysis_result.pipeline_sha256,
        ),
        (
            "K7/K6 observation SHA",
            scientific_result.observation_batch_sha256,
            analysis_result.observation_batch_sha256,
        ),
    )

    for label, actual, expected in checks:
        if actual != expected:
            raise ValidationError(
                f"K8 integration provenance failure: {label} mismatch."
            )

    if scientific_result.study_id != analysis_result.study_id:
        raise ValidationError(
            "K8 integration provenance failure: K7/K6 study ID mismatch."
        )
    if scientific_result.study_sha256 != analysis_result.study_sha256:
        raise ValidationError(
            "K8 integration provenance failure: K7/K6 study SHA mismatch."
        )
    if scientific_result.matrix_id != analysis_result.matrix_id:
        raise ValidationError(
            "K8 integration provenance failure: K7/K6 matrix ID mismatch."
        )
    if scientific_result.matrix_sha256 != analysis_result.matrix_sha256:
        raise ValidationError(
            "K8 integration provenance failure: K7/K6 matrix SHA mismatch."
        )
