from __future__ import annotations

from kernel.exceptions import ValidationError

from .analysis_contracts import CampaignComparativeAnalysisResult
from .contracts import ScientificCampaignDefinition
from .identity import campaign_sha256
from .observation_adapter import CampaignObservationBatch
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


def validate_k7_result_chain(
    *,
    campaign: ScientificCampaignDefinition,
    graph: CampaignRunGraph,
    state: CampaignStateSnapshot,
    observation_batch: CampaignObservationBatch,
    analysis_result: CampaignComparativeAnalysisResult,
) -> None:
    expected_campaign_sha = campaign_sha256(campaign)

    if graph.campaign_id != campaign.campaign_id:
        raise ValidationError(
            "K7 provenance failure: K2 graph campaign ID mismatch."
        )
    if graph.campaign_sha256 != expected_campaign_sha:
        raise ValidationError(
            "K7 provenance failure: K2 graph campaign SHA mismatch."
        )

    if state.campaign_id != campaign.campaign_id:
        raise ValidationError(
            "K7 provenance failure: K4 state campaign ID mismatch."
        )
    if state.campaign_sha256 != expected_campaign_sha:
        raise ValidationError(
            "K7 provenance failure: K4 state campaign SHA mismatch."
        )
    if state.graph_sha256 != graph.graph_sha256:
        raise ValidationError(
            "K7 provenance failure: K4 state graph SHA mismatch."
        )

    if observation_batch.campaign_sha256 != expected_campaign_sha:
        raise ValidationError(
            "K7 provenance failure: K5 batch campaign SHA mismatch."
        )
    if observation_batch.graph_sha256 != graph.graph_sha256:
        raise ValidationError(
            "K7 provenance failure: K5 batch graph SHA mismatch."
        )
    if observation_batch.state_sha256 != state.state_sha256:
        raise ValidationError(
            "K7 provenance failure: K5 batch state SHA mismatch."
        )

    if analysis_result.campaign_sha256 != expected_campaign_sha:
        raise ValidationError(
            "K7 provenance failure: K6 campaign SHA mismatch."
        )
    if analysis_result.graph_sha256 != graph.graph_sha256:
        raise ValidationError(
            "K7 provenance failure: K6 graph SHA mismatch."
        )
    if analysis_result.state_sha256 != state.state_sha256:
        raise ValidationError(
            "K7 provenance failure: K6 state SHA mismatch."
        )

    if analysis_result.study_id != observation_batch.study_id:
        raise ValidationError(
            "K7 provenance failure: K6/K5 study ID mismatch."
        )
    if analysis_result.study_sha256 != observation_batch.study_sha256:
        raise ValidationError(
            "K7 provenance failure: K6/K5 study SHA mismatch."
        )
    if analysis_result.matrix_id != observation_batch.matrix_id:
        raise ValidationError(
            "K7 provenance failure: K6/K5 matrix ID mismatch."
        )
    if analysis_result.matrix_sha256 != observation_batch.matrix_sha256:
        raise ValidationError(
            "K7 provenance failure: K6/K5 matrix SHA mismatch."
        )
