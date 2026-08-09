from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import CampaignDecisionSignal
from .feedback_contracts import CampaignEvidenceSummary


def validate_cycle_inputs(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    signals: tuple[CampaignDecisionSignal, ...],
    evidence_summaries: tuple[CampaignEvidenceSummary, ...],
) -> None:
    if graph.program_id != program.program_id:
        raise ValidationError(
            "portfolio graph program ID mismatch."
        )
    if graph.program_sha256 != program.program_sha256:
        raise ValidationError(
            "portfolio graph program SHA mismatch."
        )

    node_ids = {
        item.node_id
        for item in graph.nodes
    }

    if any(
        not isinstance(item, CampaignDecisionSignal)
        for item in signals
    ):
        raise ValidationError(
            "signals must contain CampaignDecisionSignal values."
        )

    signal_ids = [item.node_id for item in signals]
    if len(signal_ids) != len(set(signal_ids)):
        raise ValidationError(
            "cycle signal node IDs must be unique."
        )
    if set(signal_ids) != node_ids:
        raise ValidationError(
            "cycle signals must account for every portfolio node."
        )

    if any(
        not isinstance(item, CampaignEvidenceSummary)
        for item in evidence_summaries
    ):
        raise ValidationError(
            "evidence_summaries must contain CampaignEvidenceSummary values."
        )

    evidence_ids = [item.node_id for item in evidence_summaries]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValidationError(
            "cycle evidence node IDs must be unique."
        )
    if not set(evidence_ids).issubset(node_ids):
        raise ValidationError(
            "cycle evidence references unknown portfolio nodes."
        )
