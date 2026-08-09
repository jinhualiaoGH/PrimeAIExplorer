from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .scheduling_contracts import (
    CampaignCostEstimate,
    PortfolioSchedule,
    PortfolioScheduleEntry,
    PortfolioSchedulingBudget,
    ScheduleDecision,
)
from .scheduling_validation import (
    validate_cost_estimates,
    validate_schedule_against_program,
)


class BudgetAwarePortfolioScheduler:
    def build_schedule(
        self,
        *,
        program: ResearchProgramDefinition,
        graph: CampaignPortfolioGraph,
        estimates: tuple[CampaignCostEstimate, ...] | None = None,
        budget: PortfolioSchedulingBudget | None = None,
        schedule_id: str | None = None,
    ) -> PortfolioSchedule:
        if not isinstance(program, ResearchProgramDefinition):
            raise ValidationError(
                "program must be ResearchProgramDefinition."
            )
        if not isinstance(graph, CampaignPortfolioGraph):
            raise ValidationError(
                "graph must be CampaignPortfolioGraph."
            )
        if graph.program_id != program.program_id:
            raise ValidationError(
                "portfolio graph program ID mismatch."
            )
        if graph.program_sha256 != program.program_sha256:
            raise ValidationError(
                "portfolio graph program SHA mismatch."
            )

        if estimates is None:
            estimates = tuple(
                CampaignCostEstimate(
                    node_id=node.node_id,
                    run_count=node.estimated_runs,
                    cost_units=0.0,
                    wall_clock_minutes=0,
                )
                for node in graph.nodes
            )
        else:
            estimates = tuple(estimates)

        estimate_map = validate_cost_estimates(
            graph=graph,
            estimates=estimates,
        )

        if budget is None:
            envelope = program.resource_envelope
        else:
            if not isinstance(
                budget,
                PortfolioSchedulingBudget,
            ):
                raise ValidationError(
                    "budget must be PortfolioSchedulingBudget."
                )
            envelope = budget

        run_remaining = envelope.max_total_runs
        cost_remaining = envelope.max_cost_units
        wall_remaining = envelope.max_wall_clock_minutes

        scheduled = set()
        entries = []
        sequence = 0

        wave_by_node = {
            node_id: wave.wave_index
            for wave in graph.execution_waves
            for node_id in wave.node_ids
        }

        upstream_by_node = {
            node.node_id: set()
            for node in graph.nodes
        }

        for dependency in graph.dependencies:
            upstream_by_node[
                dependency.downstream_node_id
            ].add(
                dependency.upstream_node_id
            )

        node_order = sorted(
            graph.nodes,
            key=lambda node: (
                wave_by_node[node.node_id],
                node.ordinal,
                node.node_id,
            ),
        )

        scheduled_in_wave: dict[int, int] = {}

        for node in node_order:
            estimate = estimate_map[node.node_id]
            wave_index = wave_by_node[node.node_id]

            unsatisfied = (
                upstream_by_node[node.node_id]
                - scheduled
            )

            if unsatisfied:
                decision = ScheduleDecision.BLOCKED_DEPENDENCY
                reason = "dependency not scheduled"
            elif (
                scheduled_in_wave.get(wave_index, 0)
                >= envelope.max_parallel_campaigns
            ):
                decision = ScheduleDecision.DEFERRED_CONCURRENCY
                reason = "wave concurrency limit reached"
            elif estimate.run_count > run_remaining:
                decision = ScheduleDecision.DEFERRED_BUDGET
                reason = "run budget exceeded"
            elif (
                cost_remaining is not None
                and estimate.cost_units > cost_remaining
            ):
                decision = ScheduleDecision.DEFERRED_BUDGET
                reason = "cost budget exceeded"
            elif (
                wall_remaining is not None
                and estimate.wall_clock_minutes > wall_remaining
            ):
                decision = ScheduleDecision.DEFERRED_BUDGET
                reason = "wall-clock budget exceeded"
            else:
                decision = ScheduleDecision.SCHEDULED
                reason = ""
                scheduled.add(node.node_id)
                scheduled_in_wave[wave_index] = (
                    scheduled_in_wave.get(wave_index, 0)
                    + 1
                )
                run_remaining -= estimate.run_count
                if cost_remaining is not None:
                    cost_remaining -= estimate.cost_units
                if wall_remaining is not None:
                    wall_remaining -= estimate.wall_clock_minutes

            entries.append(
                PortfolioScheduleEntry(
                    sequence=sequence,
                    node_id=node.node_id,
                    wave_index=wave_index,
                    decision=decision,
                    run_count=estimate.run_count,
                    cost_units=estimate.cost_units,
                    wall_clock_minutes=estimate.wall_clock_minutes,
                    reason=reason,
                )
            )
            sequence += 1

        resolved_schedule_id = (
            schedule_id.strip()
            if isinstance(schedule_id, str)
            and schedule_id.strip()
            else (
                "PORTFOLIO-SCHEDULE-"
                + sha256_json(
                    {
                        "schema_version": "l3.0",
                        "program_sha256": program.program_sha256,
                        "portfolio_sha256": graph.portfolio_sha256,
                        "entries": [
                            item.to_dict()
                            for item in entries
                        ],
                    }
                )[:20].upper()
            )
        )

        schedule = PortfolioSchedule(
            schedule_id=resolved_schedule_id,
            program_id=program.program_id,
            program_sha256=program.program_sha256,
            portfolio_sha256=graph.portfolio_sha256,
            entries=tuple(entries),
            max_parallel_campaigns=(
                envelope.max_parallel_campaigns
            ),
            run_budget=envelope.max_total_runs,
            cost_budget=envelope.max_cost_units,
            wall_clock_budget_minutes=(
                envelope.max_wall_clock_minutes
            ),
        )

        validate_schedule_against_program(
            program=program,
            graph=graph,
            schedule=schedule,
        )

        return schedule
