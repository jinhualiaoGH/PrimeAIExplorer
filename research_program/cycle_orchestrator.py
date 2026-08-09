from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .adaptive_replanner import AdaptivePortfolioReplanner
from .autonomous_selector import AutonomousCampaignSelector
from .contracts import ResearchProgramDefinition
from .decision_contracts import (
    CampaignDecisionSignal,
    CampaignSelectionPolicy,
)
from .evidence_feedback import EvidenceFeedbackEngine
from .feedback_contracts import (
    CampaignEvidenceSummary,
    FeedbackUpdatePolicy,
)
from .portfolio_contracts import CampaignPortfolioGraph
from .portfolio_scheduler import BudgetAwarePortfolioScheduler
from .replanning_contracts import PortfolioReplanningPolicy
from .scheduling_contracts import (
    CampaignCostEstimate,
    PortfolioSchedulingBudget,
    ScheduleDecision,
)
from .cycle_contracts import (
    AutonomousResearchCycleResult,
    ResearchCyclePolicy,
    ResearchCycleRecord,
    ResearchCycleTermination,
)
from .cycle_validation import validate_cycle_inputs


class AutonomousResearchCycleOrchestrator:
    def run_cycle(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        signals: tuple[CampaignDecisionSignal, ...],
        evidence_summaries: tuple[CampaignEvidenceSummary, ...],
        cycle_index: int = 0,
        previous_cycle_sha256: str | None = None,
        cycle_policy: ResearchCyclePolicy | None = None,
        selection_policy: CampaignSelectionPolicy | None = None,
        scheduling_estimates: tuple[CampaignCostEstimate, ...] | None = None,
        scheduling_budget: PortfolioSchedulingBudget | None = None,
        feedback_policy: FeedbackUpdatePolicy | None = None,
        replanning_policy: PortfolioReplanningPolicy | None = None,
        cycle_id: str | None = None,
    ) -> tuple[
        tuple[CampaignDecisionSignal, ...],
        AutonomousResearchCycleResult,
    ]:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )

        cycle_policy = (
            ResearchCyclePolicy()
            if cycle_policy is None
            else cycle_policy
        )
        if not isinstance(cycle_policy, ResearchCyclePolicy):
            raise ValidationError(
                "cycle_policy must be ResearchCyclePolicy."
            )

        signals = tuple(signals)
        evidence_summaries = tuple(evidence_summaries)

        validate_cycle_inputs(
            program=program,
            graph=graph,
            signals=signals,
            evidence_summaries=evidence_summaries,
        )

        # L5 first incorporates evidence already produced by the prior
        # execution boundary. Its completed-node provenance is then supplied
        # to L4 so dependency-gated work can become eligible.
        updated_signals, feedback = EvidenceFeedbackEngine().update(
            program=program,
            graph=graph,
            previous_signals=signals,
            evidence_summaries=evidence_summaries,
            policy=feedback_policy,
        )

        selection = AutonomousCampaignSelector().select(
            program=program,
            graph=graph,
            signals=updated_signals,
            policy=selection_policy,
            completed_node_ids=feedback.completed_node_ids,
        )

        schedule = BudgetAwarePortfolioScheduler().build_schedule(
            program=program,
            graph=graph,
            estimates=scheduling_estimates,
            budget=scheduling_budget,
        )

        selected = set(selection.selected_node_ids)
        scheduled = {
            item.node_id
            for item in schedule.entries
            if item.decision is ScheduleDecision.SCHEDULED
        }
        executable = tuple(sorted(selected & scheduled))

        revision = AdaptivePortfolioReplanner().replan(
            program=program,
            graph=graph,
            feedback=feedback,
            selection=selection,
            policy=replanning_policy,
        )

        if cycle_index + 1 >= cycle_policy.max_cycles:
            termination = ResearchCycleTermination.MAX_CYCLES_REACHED
        elif (
            cycle_policy.stop_when_no_active
            and not revision.active_node_ids
        ):
            termination = ResearchCycleTermination.NO_ACTIVE_CAMPAIGNS
        elif (
            cycle_policy.stop_when_no_executable
            and not executable
        ):
            termination = ResearchCycleTermination.NO_EXECUTABLE_CAMPAIGNS
        else:
            termination = ResearchCycleTermination.CONTINUE

        record = ResearchCycleRecord(
            cycle_index=cycle_index,
            previous_cycle_sha256=previous_cycle_sha256,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            schedule_sha256=schedule.schedule_sha256,
            selection_sha256=selection.selection_sha256,
            feedback_sha256=feedback.feedback_sha256,
            revision_sha256=revision.revision_sha256,
            selected_node_ids=selection.selected_node_ids,
            scheduled_node_ids=tuple(scheduled),
            executable_node_ids=executable,
            completed_node_ids=feedback.completed_node_ids,
            termination=termination,
        )

        resolved_cycle_id = (
            cycle_id.strip()
            if isinstance(cycle_id, str) and cycle_id.strip()
            else (
                "RESEARCH-CYCLE-"
                + sha256_json(
                    {
                        "schema_version": "l7.0",
                        "cycle_sha256": record.cycle_sha256,
                        "policy_sha256": cycle_policy.policy_sha256,
                    }
                )[:20].upper()
            )
        )

        result = AutonomousResearchCycleResult(
            cycle_id=resolved_cycle_id,
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            policy_sha256=cycle_policy.policy_sha256,
            record=record,
            updated_signal_sha256s=tuple(
                (
                    item.node_id,
                    item.signal_sha256,
                )
                for item in updated_signals
            ),
            active_node_ids=revision.active_node_ids,
            retired_node_ids=revision.retired_node_ids,
        )

        return updated_signals, result
