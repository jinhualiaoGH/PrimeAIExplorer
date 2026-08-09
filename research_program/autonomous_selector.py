from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import ResearchPriority, ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .decision_contracts import (
    CampaignDecisionSignal,
    CampaignPriorityScore,
    CampaignSelectionDecision,
    CampaignSelectionPolicy,
    CampaignSelectionRecord,
    CampaignSelectionResult,
)
from .decision_validation import validate_selection_inputs


_PRIORITY_VALUE = {
    ResearchPriority.LOW: 0.25,
    ResearchPriority.NORMAL: 0.50,
    ResearchPriority.HIGH: 0.75,
    ResearchPriority.CRITICAL: 1.00,
}


class AutonomousCampaignSelector:
    def select(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        signals: tuple[CampaignDecisionSignal, ...],
        policy: CampaignSelectionPolicy | None = None,
        completed_node_ids: tuple[str, ...] = (),
        selection_id: str | None = None,
    ) -> CampaignSelectionResult:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )

        policy = (
            CampaignSelectionPolicy()
            if policy is None
            else policy
        )

        if not isinstance(policy, CampaignSelectionPolicy):
            raise ValidationError(
                "policy must be CampaignSelectionPolicy."
            )

        signals = tuple(signals)
        completed_node_ids = tuple(completed_node_ids)

        signal_map = validate_selection_inputs(
            program=program,
            graph=graph,
            signals=signals,
            completed_node_ids=completed_node_ids,
        )

        objective_map = {
            item.objective_id: item
            for item in program.objectives
        }

        upstream = {
            item.node_id: set()
            for item in graph.nodes
        }

        for dependency in graph.dependencies:
            upstream[
                dependency.downstream_node_id
            ].add(
                dependency.upstream_node_id
            )

        completed = set(completed_node_ids)
        scores = []

        for node in graph.nodes:
            objective = objective_map.get(node.objective_id)

            if objective is None:
                raise ValidationError(
                    "portfolio node references unknown objective."
                )

            signal = signal_map[node.node_id]
            priority_value = _PRIORITY_VALUE[objective.priority]

            total = (
                policy.objective_priority_weight * priority_value
                + policy.information_gain_weight
                * signal.expected_information_gain
                + policy.uncertainty_reduction_weight
                * signal.uncertainty_reduction
                + policy.novelty_weight
                * signal.novelty_value
                + policy.evidence_value_weight
                * signal.evidence_value
                - policy.redundancy_penalty_weight
                * signal.redundancy_penalty
            )

            scores.append(
                CampaignPriorityScore(
                    node_id=node.node_id,
                    objective_id=node.objective_id,
                    objective_priority_value=priority_value,
                    signal_sha256=signal.signal_sha256,
                    total_score=total,
                )
            )

        score_map = {
            item.node_id: item
            for item in scores
        }

        ranking = sorted(
            graph.nodes,
            key=lambda node: (
                -score_map[node.node_id].total_score,
                node.ordinal,
                node.node_id,
            ),
        )

        selected_count = 0
        records = []

        for rank, node in enumerate(ranking):
            score = score_map[node.node_id]
            missing_upstream = upstream[node.node_id] - completed

            if missing_upstream:
                decision = CampaignSelectionDecision.BLOCKED_DEPENDENCY
                reason = "upstream dependency is not completed"
            elif score.total_score < policy.minimum_score:
                decision = CampaignSelectionDecision.REJECTED_THRESHOLD
                reason = "priority score below minimum"
            elif selected_count >= policy.max_selected_campaigns:
                decision = CampaignSelectionDecision.REJECTED_LIMIT
                reason = "selection limit reached"
            else:
                decision = CampaignSelectionDecision.SELECTED
                reason = ""
                selected_count += 1

            records.append(
                CampaignSelectionRecord(
                    rank=rank,
                    node_id=node.node_id,
                    decision=decision,
                    total_score=score.total_score,
                    reason=reason,
                )
            )

        resolved_selection_id = (
            selection_id.strip()
            if isinstance(selection_id, str)
            and selection_id.strip()
            else (
                "CAMPAIGN-SELECTION-"
                + sha256_json(
                    {
                        "schema_version": "l4.0",
                        "program_sha256": program.program_sha256,
                        "portfolio_sha256": graph.portfolio_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "completed_node_ids": sorted(completed),
                        "records": [
                            item.to_dict()
                            for item in records
                        ],
                    }
                )[:20].upper()
            )
        )

        return CampaignSelectionResult(
            selection_id=resolved_selection_id,
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            policy_sha256=policy.policy_sha256,
            completed_node_ids=tuple(completed),
            scores=tuple(scores),
            records=tuple(records),
        )
