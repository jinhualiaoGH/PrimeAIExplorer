from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ResearchProgramDefinition
from .portfolio_contracts import CampaignPortfolioGraph
from .scheduling_contracts import (
    CampaignCostEstimate,
    PortfolioSchedule,
    ScheduleDecision,
)


def validate_cost_estimates(
    *,
    graph: CampaignPortfolioGraph,
    estimates: tuple[CampaignCostEstimate, ...],
) -> dict[str, CampaignCostEstimate]:
    node_ids = {
        item.node_id
        for item in graph.nodes
    }

    if any(
        not isinstance(item, CampaignCostEstimate)
        for item in estimates
    ):
        raise ValidationError(
            "estimates must contain CampaignCostEstimate values."
        )

    estimate_map = {
        item.node_id: item
        for item in estimates
    }

    if len(estimate_map) != len(estimates):
        raise ValidationError(
            "cost estimate node IDs must be unique."
        )

    missing = node_ids - set(estimate_map)
    extra = set(estimate_map) - node_ids

    if missing:
        raise ValidationError(
            "cost estimates missing portfolio nodes."
        )
    if extra:
        raise ValidationError(
            "cost estimates reference unknown portfolio nodes."
        )

    return estimate_map


def validate_schedule_against_program(
    *,
    program: ResearchProgramDefinition,
    graph: CampaignPortfolioGraph,
    schedule: PortfolioSchedule,
) -> None:
    if graph.program_id != program.program_id:
        raise ValidationError(
            "portfolio graph program ID mismatch."
        )
    if graph.program_sha256 != program.program_sha256:
        raise ValidationError(
            "portfolio graph program SHA mismatch."
        )
    if schedule.program_id != program.program_id:
        raise ValidationError(
            "schedule program ID mismatch."
        )
    if schedule.program_sha256 != program.program_sha256:
        raise ValidationError(
            "schedule program SHA mismatch."
        )
    if schedule.portfolio_sha256 != graph.portfolio_sha256:
        raise ValidationError(
            "schedule portfolio SHA mismatch."
        )

    if (
        schedule.max_parallel_campaigns
        > program.resource_envelope.max_parallel_campaigns
    ):
        raise ValidationError(
            "schedule exceeds program max_parallel_campaigns."
        )
    if (
        schedule.scheduled_runs
        > program.resource_envelope.max_total_runs
    ):
        raise ValidationError(
            "schedule exceeds program max_total_runs."
        )

    if (
        program.resource_envelope.max_cost_units is not None
        and schedule.scheduled_cost_units
        > program.resource_envelope.max_cost_units
    ):
        raise ValidationError(
            "schedule exceeds program max_cost_units."
        )

    if (
        program.resource_envelope.max_wall_clock_minutes is not None
        and schedule.scheduled_wall_clock_minutes
        > program.resource_envelope.max_wall_clock_minutes
    ):
        raise ValidationError(
            "schedule exceeds program max_wall_clock_minutes."
        )

    node_ids = {
        item.node_id
        for item in graph.nodes
    }

    if {
        item.node_id
        for item in schedule.entries
    } != node_ids:
        raise ValidationError(
            "schedule must account for every portfolio node."
        )

    scheduled = {
        item.node_id
        for item in schedule.entries
        if item.decision is ScheduleDecision.SCHEDULED
    }

    for dependency in graph.dependencies:
        if (
            dependency.downstream_node_id in scheduled
            and dependency.upstream_node_id not in scheduled
        ):
            raise ValidationError(
                "scheduled node has unscheduled dependency."
            )
