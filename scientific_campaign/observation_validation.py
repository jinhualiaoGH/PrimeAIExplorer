from __future__ import annotations

from kernel.exceptions import ValidationError

from comparative_science import (
    ComparativeStudyDefinition,
    ExperimentalMatrix,
)

from .contracts import ScientificCampaignDefinition
from .run_graph import CampaignRunGraph
from .state_contracts import CampaignStateSnapshot


def validate_k5_provenance(
    *,
    campaign: ScientificCampaignDefinition,
    graph: CampaignRunGraph,
    state: CampaignStateSnapshot,
    study: ComparativeStudyDefinition,
    matrix: ExperimentalMatrix,
) -> None:
    if campaign.study.study_id != study.study_id:
        raise ValidationError(
            "K5 provenance failure: campaign study ID does not match J1."
        )
    if campaign.study.study_sha256 != study.study_sha256:
        raise ValidationError(
            "K5 provenance failure: campaign study SHA does not match J1."
        )
    if matrix.study_sha256 != study.study_sha256:
        raise ValidationError(
            "K5 provenance failure: J2 matrix does not match J1 study."
        )
    if graph.campaign_sha256 != state.campaign_sha256:
        raise ValidationError(
            "K5 provenance failure: K2 graph and K4 state campaign SHA differ."
        )
    if graph.graph_sha256 != state.graph_sha256:
        raise ValidationError(
            "K5 provenance failure: K2 graph and K4 state graph SHA differ."
        )
