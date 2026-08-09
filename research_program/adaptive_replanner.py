from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import (
    CampaignSelectionDecision,
    CampaignSelectionResult,
)
from .feedback_contracts import EvidenceFeedbackResult
from .replanning_contracts import (
    AdaptivePortfolioRevision,
    PortfolioReplanRecord,
    PortfolioReplanningPolicy,
    ReplanDecision,
)
from .replanning_validation import validate_replanning_inputs


class AdaptivePortfolioReplanner:
    def replan(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        feedback: EvidenceFeedbackResult,
        selection: CampaignSelectionResult,
        policy: PortfolioReplanningPolicy | None = None,
        revision_id: str | None = None,
    ) -> AdaptivePortfolioRevision:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )
        if not isinstance(feedback, EvidenceFeedbackResult):
            raise ValidationError(
                "feedback must be EvidenceFeedbackResult."
            )
        if not isinstance(selection, CampaignSelectionResult):
            raise ValidationError(
                "selection must be CampaignSelectionResult."
            )

        policy = (
            PortfolioReplanningPolicy()
            if policy is None
            else policy
        )

        if not isinstance(policy, PortfolioReplanningPolicy):
            raise ValidationError(
                "policy must be PortfolioReplanningPolicy."
            )

        validate_replanning_inputs(
            program=program,
            graph=graph,
            feedback=feedback,
            selection=selection,
        )

        completed = set(feedback.completed_node_ids)
        record_by_node = {
            item.node_id: item
            for item in selection.records
        }

        active = []
        retired = []
        records = []

        for node in graph.nodes:
            selection_record = record_by_node[node.node_id]

            if node.node_id in completed and policy.retire_completed:
                decision = ReplanDecision.COMPLETE
                reason = "completed evidence incorporated"
                retired.append(node.node_id)
            elif (
                selection_record.decision
                is CampaignSelectionDecision.BLOCKED_DEPENDENCY
            ):
                decision = ReplanDecision.BLOCKED_DEPENDENCY
                reason = "dependency remains incomplete"
                active.append(node.node_id)
            elif (
                selection_record.total_score
                < policy.minimum_remaining_score
            ):
                decision = ReplanDecision.RETIRE_LOW_VALUE
                reason = "score below remaining-portfolio threshold"
                retired.append(node.node_id)
            else:
                decision = ReplanDecision.KEEP
                reason = ""
                active.append(node.node_id)

            records.append(
                PortfolioReplanRecord(
                    node_id=node.node_id,
                    ordinal=node.ordinal,
                    decision=decision,
                    score=selection_record.total_score,
                    reason=reason,
                )
            )

        resolved_revision_id = (
            revision_id.strip()
            if isinstance(revision_id, str)
            and revision_id.strip()
            else (
                "PORTFOLIO-REVISION-"
                + sha256_json(
                    {
                        "schema_version": "l6.0",
                        "program_sha256": program.program_sha256,
                        "source_portfolio_sha256": graph.portfolio_sha256,
                        "feedback_sha256": feedback.feedback_sha256,
                        "selection_sha256": selection.selection_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "active_node_ids": sorted(active),
                        "retired_node_ids": sorted(retired),
                    }
                )[:20].upper()
            )
        )

        return AdaptivePortfolioRevision(
            revision_id=resolved_revision_id,
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            source_portfolio_sha256=graph.portfolio_sha256,
            feedback_sha256=feedback.feedback_sha256,
            selection_sha256=selection.selection_sha256,
            policy_sha256=policy.policy_sha256,
            completed_node_ids=tuple(completed),
            active_node_ids=tuple(active),
            retired_node_ids=tuple(retired),
            records=tuple(records),
        )
