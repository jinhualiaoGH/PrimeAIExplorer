from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import CampaignDecisionSignal


def validate_selection_inputs(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    signals: tuple[CampaignDecisionSignal, ...],
    completed_node_ids: tuple[str, ...],
) -> dict[str, CampaignDecisionSignal]:
    if graph.program_id != program.program_id:
        raise ValidationError(
            "portfolio graph program ID mismatch."
        )
    if graph.program_sha256 != program.program_sha256:
        raise ValidationError(
            "portfolio graph program SHA mismatch."
        )

    if any(
        not isinstance(item, CampaignDecisionSignal)
        for item in signals
    ):
        raise ValidationError(
            "signals must contain CampaignDecisionSignal values."
        )

    signal_map = {
        item.node_id: item
        for item in signals
    }

    if len(signal_map) != len(signals):
        raise ValidationError(
            "decision signal node IDs must be unique."
        )

    node_ids = {
        item.node_id
        for item in graph.nodes
    }

    missing = node_ids - set(signal_map)
    extra = set(signal_map) - node_ids

    if missing:
        raise ValidationError(
            "decision signals missing portfolio nodes."
        )
    if extra:
        raise ValidationError(
            "decision signals reference unknown portfolio nodes."
        )

    completed = set(completed_node_ids)

    if not completed.issubset(node_ids):
        raise ValidationError(
            "completed_node_ids reference unknown portfolio nodes."
        )

    return signal_map
