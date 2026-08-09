from __future__ import annotations

from kernel.exceptions import ValidationError

from .execution_contracts import NodeExecutionOutcome
from .execution_report import CampaignExecutionReport
from .run_graph import CampaignRunGraph
from .state_contracts import (
    CampaignStateSnapshot,
    CampaignStateStatus,
)


def state_from_execution_report(
    report: CampaignExecutionReport,
    *,
    status: CampaignStateStatus | str | None = None,
) -> CampaignStateSnapshot:
    if not isinstance(report, CampaignExecutionReport):
        raise ValidationError(
            "report must be CampaignExecutionReport."
        )

    resolved_status = status
    if resolved_status is None:
        resolved_status = (
            CampaignStateStatus.COMPLETE
            if report.complete
            else CampaignStateStatus.INTERRUPTED
        )

    return CampaignStateSnapshot(
        campaign_id=report.campaign_id,
        campaign_sha256=report.campaign_sha256,
        graph_sha256=report.graph_sha256,
        status=resolved_status,
        outcomes=report.outcomes,
    )


def partial_state(
    *,
    campaign_id: str,
    campaign_sha256: str,
    graph: CampaignRunGraph,
    outcomes: tuple[NodeExecutionOutcome, ...],
    status: CampaignStateStatus | str = CampaignStateStatus.INTERRUPTED,
) -> CampaignStateSnapshot:
    if not isinstance(graph, CampaignRunGraph):
        raise ValidationError(
            "graph must be CampaignRunGraph."
        )

    graph_node_ids = {
        node.node_id
        for node in graph.nodes
    }

    for outcome in outcomes:
        if outcome.node_id not in graph_node_ids:
            raise ValidationError(
                "partial state outcome references unknown graph node."
            )

    return CampaignStateSnapshot(
        campaign_id=campaign_id,
        campaign_sha256=campaign_sha256,
        graph_sha256=graph.graph_sha256,
        status=status,
        outcomes=outcomes,
    )
