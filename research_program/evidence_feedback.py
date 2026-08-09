from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import CampaignDecisionSignal
from .feedback_contracts import (
    CampaignEvidenceSummary,
    CampaignFeedbackRecord,
    EvidenceFeedbackResult,
    FeedbackUpdatePolicy,
)
from .feedback_validation import validate_feedback_inputs


def _blend(previous: float, observed: float, retention: float) -> float:
    return (
        retention * observed
        + (1.0 - retention) * previous
    )


class EvidenceFeedbackEngine:
    def update(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        previous_signals: tuple[CampaignDecisionSignal, ...],
        evidence_summaries: tuple[CampaignEvidenceSummary, ...],
        policy: FeedbackUpdatePolicy | None = None,
        feedback_id: str | None = None,
    ) -> tuple[
        tuple[CampaignDecisionSignal, ...],
        EvidenceFeedbackResult,
    ]:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )

        policy = (
            FeedbackUpdatePolicy()
            if policy is None
            else policy
        )

        if not isinstance(policy, FeedbackUpdatePolicy):
            raise ValidationError(
                "policy must be FeedbackUpdatePolicy."
            )

        previous_signals = tuple(previous_signals)
        evidence_summaries = tuple(evidence_summaries)

        signal_map, evidence_map = validate_feedback_inputs(
            program=program,
            graph=graph,
            previous_signals=previous_signals,
            evidence_summaries=evidence_summaries,
        )

        updated = []
        records = []

        for node in graph.nodes:
            previous = signal_map[node.node_id]
            evidence = evidence_map.get(node.node_id)

            if evidence is None:
                current = previous
            else:
                current = CampaignDecisionSignal(
                    node_id=node.node_id,
                    expected_information_gain=_blend(
                        previous.expected_information_gain,
                        evidence.information_gain,
                        policy.information_gain_retention,
                    ),
                    uncertainty_reduction=_blend(
                        previous.uncertainty_reduction,
                        1.0 - evidence.uncertainty_remaining,
                        policy.uncertainty_retention,
                    ),
                    novelty_value=_blend(
                        previous.novelty_value,
                        evidence.novelty_observed,
                        policy.novelty_retention,
                    ),
                    evidence_value=_blend(
                        previous.evidence_value,
                        evidence.evidence_strength,
                        policy.evidence_retention,
                    ),
                    redundancy_penalty=_blend(
                        previous.redundancy_penalty,
                        evidence.redundancy_observed,
                        policy.redundancy_retention,
                    ),
                )

                records.append(
                    CampaignFeedbackRecord(
                        node_id=node.node_id,
                        previous_signal_sha256=previous.signal_sha256,
                        evidence_summary_sha256=evidence.summary_sha256,
                        updated_signal_sha256=current.signal_sha256,
                    )
                )

            updated.append(current)

        completed_node_ids = tuple(
            sorted(evidence_map)
        )

        resolved_feedback_id = (
            feedback_id.strip()
            if isinstance(feedback_id, str)
            and feedback_id.strip()
            else (
                "EVIDENCE-FEEDBACK-"
                + sha256_json(
                    {
                        "schema_version": "l5.0",
                        "program_sha256": program.program_sha256,
                        "portfolio_sha256": graph.portfolio_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "completed_node_ids": list(completed_node_ids),
                        "records": [
                            item.to_dict()
                            for item in records
                        ],
                    }
                )[:20].upper()
            )
        )

        result = EvidenceFeedbackResult(
            feedback_id=resolved_feedback_id,
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            policy_sha256=policy.policy_sha256,
            completed_node_ids=completed_node_ids,
            records=tuple(records),
        )

        return tuple(updated), result
