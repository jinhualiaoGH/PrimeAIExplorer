from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import CampaignSelectionResult
from .feedback_contracts import EvidenceFeedbackResult


def validate_replanning_inputs(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    feedback: EvidenceFeedbackResult,
    selection: CampaignSelectionResult,
) -> None:
    if graph.program_id != program.program_id:
        raise ValidationError(
            "portfolio graph program ID mismatch."
        )
    if graph.program_sha256 != program.program_sha256:
        raise ValidationError(
            "portfolio graph program SHA mismatch."
        )

    if feedback.program_id != program.program_id:
        raise ValidationError(
            "feedback program ID mismatch."
        )
    if feedback.program_sha256 != program.program_sha256:
        raise ValidationError(
            "feedback program SHA mismatch."
        )
    if feedback.portfolio_sha256 != graph.portfolio_sha256:
        raise ValidationError(
            "feedback portfolio SHA mismatch."
        )

    if selection.program_id != program.program_id:
        raise ValidationError(
            "selection program ID mismatch."
        )
    if selection.program_sha256 != program.program_sha256:
        raise ValidationError(
            "selection program SHA mismatch."
        )
    if selection.portfolio_sha256 != graph.portfolio_sha256:
        raise ValidationError(
            "selection portfolio SHA mismatch."
        )

    if tuple(sorted(selection.completed_node_ids)) != tuple(
        sorted(feedback.completed_node_ids)
    ):
        raise ValidationError(
            "selection completed-node provenance does not match feedback."
        )
