from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    BudgetAwarePortfolioScheduler,
    CampaignCostEstimate,
    CampaignPortfolioMaterializer,
    CampaignTemplateRef,
    CriterionDirection,
    ObjectiveCampaignBinding,
    PortfolioPlanDependency,
    PortfolioSchedulingBudget,
    ResearchObjective,
    ResearchPortfolioPlanner,
    ResearchProgramDefinition,
    ResearchQuestion,
    ResourceEnvelope,
    ScheduleDecision,
    SuccessCriterion,
)


def objective(oid):
    return ResearchObjective(
        objective_id=oid,
        title=f"Objective {oid}",
        questions=(
            ResearchQuestion(
                f"Q-{oid}",
                f"Question for {oid}",
            ),
        ),
        success_criteria=(
            SuccessCriterion(
                f"C-{oid}",
                "accuracy",
                CriterionDirection.AT_LEAST,
                0.8,
            ),
        ),
    )


def template(tid):
    return CampaignTemplateRef(
        tid,
        "1",
        f"Template {tid}",
    )


def program(
    *,
    max_campaigns=10,
    max_total_runs=100,
    max_parallel_campaigns=2,
    max_cost_units=None,
    max_wall_clock_minutes=None,
):
    return ResearchProgramDefinition(
        program_id="PROGRAM-L3",
        title="L3 scheduler program",
        objectives=(
            objective("OBJ-A"),
            objective("OBJ-B"),
            objective("OBJ-C"),
        ),
        campaign_templates=(
            template("TPL-A"),
        ),
        resource_envelope=ResourceEnvelope(
            max_campaigns=max_campaigns,
            max_total_runs=max_total_runs,
            max_parallel_campaigns=max_parallel_campaigns,
            max_cost_units=max_cost_units,
            max_wall_clock_minutes=max_wall_clock_minutes,
        ),
    )


def scheduling_budget(
    *,
    max_total_runs,
    max_parallel_campaigns=3,
    max_cost_units=None,
    max_wall_clock_minutes=None,
):
    return PortfolioSchedulingBudget(
        max_total_runs=max_total_runs,
        max_parallel_campaigns=max_parallel_campaigns,
        max_cost_units=max_cost_units,
        max_wall_clock_minutes=max_wall_clock_minutes,
    )


def graph_for(p, *, dependency=False):
    bindings = (
        ObjectiveCampaignBinding(
            "OBJ-A",
            "TPL-A",
            "1",
            estimated_runs=3,
        ),
        ObjectiveCampaignBinding(
            "OBJ-B",
            "TPL-A",
            "1",
            estimated_runs=4,
        ),
        ObjectiveCampaignBinding(
            "OBJ-C",
            "TPL-A",
            "1",
            estimated_runs=5,
        ),
    )

    planner = ResearchPortfolioPlanner()

    base = planner.build_plan(
        p,
        bindings=bindings,
    )

    dependencies = ()

    if dependency:
        dependencies = (
            PortfolioPlanDependency(
                base.items[0].plan_item_id,
                base.items[2].plan_item_id,
            ),
        )

    plan = planner.build_plan(
        p,
        bindings=bindings,
        dependencies=dependencies,
    )

    graph = CampaignPortfolioMaterializer().materialize(
        program=p,
        plan=plan,
    )

    return graph


def default_estimates(graph):
    values = {
        0: (3, 5.0, 10),
        1: (4, 7.0, 20),
        2: (5, 9.0, 30),
    }

    return tuple(
        CampaignCostEstimate(
            node.node_id,
            *values[node.ordinal],
        )
        for node in graph.nodes
    )


def test_default_schedule():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert len(schedule.entries) == 3


def test_schedule_sha():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert len(schedule.schedule_sha256) == 64


def test_schedule_deterministic():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph)
    engine = BudgetAwarePortfolioScheduler()

    a = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
    )
    b = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=tuple(reversed(estimates)),
    )

    assert a.schedule_sha256 == b.schedule_sha256


def test_all_scheduled_when_budget_sufficient():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
        max_cost_units=30.0,
        max_wall_clock_minutes=100,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert all(
        item.decision is ScheduleDecision.SCHEDULED
        for item in schedule.entries
    )



def test_scheduling_budget_is_independent_of_program_envelope():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    budget = scheduling_budget(
        max_total_runs=7,
        max_parallel_campaigns=2,
    )

    assert p.resource_envelope.max_total_runs == 20
    assert budget.max_total_runs == 7
    assert budget.max_parallel_campaigns == 2
    assert graph.program_sha256 == p.program_sha256


def test_explicit_budget_does_not_change_program_identity():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    program_sha_before = p.program_sha256
    graph_sha_before = graph.portfolio_sha256

    BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert p.program_sha256 == program_sha_before
    assert graph.portfolio_sha256 == graph_sha_before


def test_default_budget_preserves_program_envelope_behavior():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)
    estimates = default_estimates(graph)

    implicit = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
    )

    explicit = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        budget=scheduling_budget(
            max_total_runs=p.resource_envelope.max_total_runs,
            max_parallel_campaigns=(
                p.resource_envelope.max_parallel_campaigns
            ),
            max_cost_units=(
                p.resource_envelope.max_cost_units
            ),
            max_wall_clock_minutes=(
                p.resource_envelope.max_wall_clock_minutes
            ),
        ),
    )

    assert implicit.entries == explicit.entries


def test_invalid_explicit_scheduling_budget_type_rejected():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    with pytest.raises(ValidationError):
        BudgetAwarePortfolioScheduler().build_schedule(
            program=p,
            graph=graph,
            estimates=default_estimates(graph),
            budget="invalid",
        )

def test_run_budget_defers():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert (
        schedule.entries[2].decision
        is ScheduleDecision.DEFERRED_BUDGET
    )

def test_cost_budget_defers():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
        max_cost_units=12.0,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.entries[2].decision is ScheduleDecision.DEFERRED_BUDGET


def test_wall_budget_defers():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
        max_wall_clock_minutes=30,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.entries[2].decision is ScheduleDecision.DEFERRED_BUDGET


def test_concurrency_defers_same_wave():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=2,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.entries[2].decision is ScheduleDecision.DEFERRED_CONCURRENCY


def test_dependency_allows_downstream_if_upstream_scheduled():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=2,
    )
    graph = graph_for(p, dependency=True)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    downstream = graph.dependencies[0].downstream_node_id
    entry = next(
        item
        for item in schedule.entries
        if item.node_id == downstream
    )
    assert entry.decision is ScheduleDecision.SCHEDULED


def test_dependency_blocks_if_upstream_budget_deferred():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p, dependency=True)
    estimates = list(default_estimates(graph))

    upstream = graph.dependencies[0].upstream_node_id
    estimates = tuple(
        replace(item, run_count=9)
        if item.node_id == upstream
        else item
        for item in estimates
    )

    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        budget=scheduling_budget(
            max_total_runs=8,
            max_parallel_campaigns=3,
        ),
    )

    downstream = graph.dependencies[0].downstream_node_id
    entry = next(
        item
        for item in schedule.entries
        if item.node_id == downstream
    )

    assert (
        entry.decision
        is ScheduleDecision.BLOCKED_DEPENDENCY
    )

def test_missing_estimate_rejected():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph)[:-1]
    with pytest.raises(ValidationError):
        BudgetAwarePortfolioScheduler().build_schedule(
            program=p,
            graph=graph,
            estimates=estimates,
        )


def test_extra_estimate_rejected():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph) + (
        CampaignCostEstimate(
            "UNKNOWN",
            1,
        ),
    )
    with pytest.raises(ValidationError):
        BudgetAwarePortfolioScheduler().build_schedule(
            program=p,
            graph=graph,
            estimates=estimates,
        )


def test_duplicate_estimate_rejected():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph)
    with pytest.raises(ValidationError):
        BudgetAwarePortfolioScheduler().build_schedule(
            program=p,
            graph=graph,
            estimates=estimates + (estimates[0],),
        )


def test_default_estimates_use_node_runs():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
    )
    assert [
        item.run_count
        for item in schedule.entries
    ] == [
        node.estimated_runs
        for node in graph.nodes
    ]


def test_scheduled_runs():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.scheduled_runs == 12


def test_scheduled_cost():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
        max_cost_units=30.0,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.scheduled_cost_units == 21.0


def test_scheduled_wall_clock():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
        max_wall_clock_minutes=100,
    )
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert schedule.scheduled_wall_clock_minutes == 60


def test_schedule_to_dict():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert (
        schedule.to_dict()["schedule_sha256"]
        == schedule.schedule_sha256
    )


def test_custom_schedule_id_does_not_change_sha():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph)
    engine = BudgetAwarePortfolioScheduler()
    a = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        schedule_id="S-A",
    )
    b = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        schedule_id="S-B",
    )
    assert a.schedule_sha256 == b.schedule_sha256


def test_graph_program_mismatch_rejected():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    other = replace(
        p,
        program_id="OTHER",
    )
    with pytest.raises(ValidationError):
        BudgetAwarePortfolioScheduler().build_schedule(
            program=other,
            graph=graph,
            estimates=default_estimates(graph),
        )


def test_estimate_run_count_positive():
    with pytest.raises(ValidationError):
        CampaignCostEstimate(
            "NODE",
            0,
        )


def test_estimate_negative_cost_rejected():
    with pytest.raises(ValidationError):
        CampaignCostEstimate(
            "NODE",
            1,
            -1.0,
        )


def test_estimate_negative_time_rejected():
    with pytest.raises(ValidationError):
        CampaignCostEstimate(
            "NODE",
            1,
            0.0,
            -1,
        )


def test_schedule_entry_order_is_graph_order():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert [
        entry.node_id
        for entry in schedule.entries
    ] == [
        node.node_id
        for node in graph.nodes
    ]


def test_schedule_accounts_for_all_nodes():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
    )
    assert {
        entry.node_id
        for entry in schedule.entries
    } == {
        node.node_id
        for node in graph.nodes
    }


def test_schedule_sha_changes_with_budget():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)
    estimates = default_estimates(graph)

    s1 = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        budget=scheduling_budget(
            max_total_runs=20,
            max_parallel_campaigns=3,
        ),
    )

    s2 = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert s1.schedule_sha256 != s2.schedule_sha256

def test_schedule_sha_changes_with_cost_estimate():
    p = program(max_parallel_campaigns=3)
    graph = graph_for(p)
    estimates = default_estimates(graph)
    modified = tuple(
        replace(item, cost_units=item.cost_units + 1.0)
        if item.node_id == graph.nodes[0].node_id
        else item
        for item in estimates
    )

    engine = BudgetAwarePortfolioScheduler()
    a = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=estimates,
    )
    b = engine.build_schedule(
        program=p,
        graph=graph,
        estimates=modified,
    )

    assert a.schedule_sha256 != b.schedule_sha256


def test_no_budget_mutation_of_graph():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)
    before = graph.portfolio_sha256

    BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert graph.portfolio_sha256 == before

def test_deferred_entries_property():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert len(schedule.deferred_entries) == 1

def test_scheduled_entries_property():
    p = program(
        max_total_runs=20,
        max_parallel_campaigns=3,
    )
    graph = graph_for(p)

    schedule = BudgetAwarePortfolioScheduler().build_schedule(
        program=p,
        graph=graph,
        estimates=default_estimates(graph),
        budget=scheduling_budget(
            max_total_runs=7,
            max_parallel_campaigns=3,
        ),
    )

    assert len(schedule.scheduled_entries) == 2
