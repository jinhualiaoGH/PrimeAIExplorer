from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ScientificCampaignDefinition
from .identity import campaign_sha256
from .run_graph import CampaignRunGraph
from .state_contracts import (
    CampaignStateSnapshot,
    ResumePlan,
)


class CampaignResumePlanner:
    def build_resume_plan(
        self,
        *,
        campaign: ScientificCampaignDefinition,
        graph: CampaignRunGraph,
        state: CampaignStateSnapshot,
    ) -> ResumePlan:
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

        expected_campaign_sha = campaign_sha256(campaign)

        if state.campaign_id != campaign.campaign_id:
            raise ValidationError(
                "state/campaign ID mismatch."
            )
        if state.campaign_sha256 != expected_campaign_sha:
            raise ValidationError(
                "state/campaign SHA mismatch."
            )
        if graph.campaign_sha256 != expected_campaign_sha:
            raise ValidationError(
                "graph/campaign SHA mismatch."
            )
        if state.graph_sha256 != graph.graph_sha256:
            raise ValidationError(
                "state/graph SHA mismatch."
            )

        graph_node_ids = {
            node.node_id
            for node in graph.nodes
        }

        for outcome in state.outcomes:
            if outcome.node_id not in graph_node_ids:
                raise ValidationError(
                    "state references node absent from graph."
                )

        protected_success = set(
            state.successful_node_ids
        )

        resume_nodes = tuple(
            node.node_id
            for node in graph.nodes
            if node.node_id not in protected_success
        )

        return ResumePlan(
            campaign_sha256=expected_campaign_sha,
            graph_sha256=graph.graph_sha256,
            checkpoint_state_sha256=state.state_sha256,
            protected_success_node_ids=tuple(
                protected_success
            ),
            resume_node_ids=resume_nodes,
            satisfied_node_ids=tuple(
                protected_success
            ),
        )


def merge_resumed_outcomes(
    *,
    original_state: CampaignStateSnapshot,
    resumed_outcomes,
):
    from .state_contracts import CampaignStateSnapshot, CampaignStateStatus

    replacement = {
        outcome.node_id: outcome
        for outcome in resumed_outcomes
    }

    protected = {
        outcome.node_id: outcome
        for outcome in original_state.outcomes
        if outcome.node_id in original_state.successful_node_ids
    }

    overlap = set(protected) & set(replacement)
    if overlap:
        raise ValidationError(
            "resume attempted to replace validated successful node outcomes."
        )

    merged = dict(protected)
    merged.update(replacement)

    return CampaignStateSnapshot(
        campaign_id=original_state.campaign_id,
        campaign_sha256=original_state.campaign_sha256,
        graph_sha256=original_state.graph_sha256,
        status=CampaignStateStatus.COMPLETE,
        outcomes=tuple(merged.values()),
    )
