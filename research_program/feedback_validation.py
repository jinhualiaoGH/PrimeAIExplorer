from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import CampaignDecisionSignal
from .feedback_contracts import CampaignEvidenceSummary


def validate_feedback_inputs(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    previous_signals: tuple[CampaignDecisionSignal, ...],
    evidence_summaries: tuple[CampaignEvidenceSummary, ...],
) -> tuple[
    dict[str, CampaignDecisionSignal],
    dict[str, CampaignEvidenceSummary],
]:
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
        for item in previous_signals
    ):
        raise ValidationError(
            "previous_signals must contain CampaignDecisionSignal values."
        )

    if any(
        not isinstance(item, CampaignEvidenceSummary)
        for item in evidence_summaries
    ):
        raise ValidationError(
            "evidence_summaries must contain CampaignEvidenceSummary values."
        )

    signal_map = {
        item.node_id: item
        for item in previous_signals
    }
    evidence_map = {
        item.node_id: item
        for item in evidence_summaries
    }

    if len(signal_map) != len(previous_signals):
        raise ValidationError(
            "previous signal node IDs must be unique."
        )
    if len(evidence_map) != len(evidence_summaries):
        raise ValidationError(
            "evidence summary node IDs must be unique."
        )

    if set(signal_map) != node_ids:
        raise ValidationError(
            "previous signals must account for every portfolio node."
        )

    if not set(evidence_map).issubset(node_ids):
        raise ValidationError(
            "evidence summaries reference unknown portfolio nodes."
        )

    return signal_map, evidence_map
