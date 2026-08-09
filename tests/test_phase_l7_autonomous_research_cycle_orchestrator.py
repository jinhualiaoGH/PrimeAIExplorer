from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    AutonomousResearchCycleOrchestrator,
    CampaignCostEstimate,
    CampaignDecisionSignal,
    CampaignEvidenceSummary,
    CampaignPortfolioMaterializer,
    CampaignSelectionPolicy,
    CampaignTemplateRef,
    CriterionDirection,
    EvidenceDisposition,
    ObjectiveCampaignBinding,
    PortfolioPlanDependency,
    PortfolioReplanningPolicy,
    PortfolioSchedulingBudget,
    ResearchCyclePolicy,
    ResearchCycleTermination,
    ResearchObjective,
    ResearchPortfolioPlanner,
    ResearchPriority,
    ResearchProgramDefinition,
    ResearchQuestion,
    ResourceEnvelope,
    SuccessCriterion,
)


def objective(oid, priority):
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
        priority=priority,
    )


def stack():
    program = ResearchProgramDefinition(
        program_id="PROGRAM-L7",
        title="L7 autonomous research cycle",
        objectives=(
            objective("OBJ-A", ResearchPriority.CRITICAL),
            objective("OBJ-B", ResearchPriority.HIGH),
            objective("OBJ-C", ResearchPriority.NORMAL),
        ),
        campaign_templates=(
            CampaignTemplateRef(
                "TPL-A",
                "1",
                "scientific campaign",
            ),
        ),
        resource_envelope=ResourceEnvelope(
            max_campaigns=10,
            max_total_runs=100,
            max_parallel_campaigns=3,
        ),
    )

    bindings = (
        ObjectiveCampaignBinding("OBJ-A", "TPL-A", "1"),
        ObjectiveCampaignBinding("OBJ-B", "TPL-A", "1"),
        ObjectiveCampaignBinding("OBJ-C", "TPL-A", "1"),
    )

    planner = ResearchPortfolioPlanner()
    base = planner.build_plan(program, bindings=bindings)

    dependency = PortfolioPlanDependency(
        base.items[0].plan_item_id,
        base.items[2].plan_item_id,
    )

    plan = planner.build_plan(
        program,
        bindings=bindings,
        dependencies=(dependency,),
    )

    graph = CampaignPortfolioMaterializer().materialize(
        program=program,
        plan=plan,
    )

    signals = tuple(
        CampaignDecisionSignal(
            node_id=node.node_id,
            expected_information_gain={
                0: 0.8,
                1: 0.6,
                2: 0.5,
            }[node.ordinal],
            uncertainty_reduction=0.5,
            novelty_value=0.5,
            evidence_value=0.5,
            redundancy_penalty=0.1,
        )
        for node in graph.nodes
    )

    estimates = tuple(
        CampaignCostEstimate(
            node_id=node.node_id,
            run_count=1,
        )
        for node in graph.nodes
    )

    return program, graph, signals, estimates


def evidence_for(graph, ordinals=(0,)):
    return tuple(
        CampaignEvidenceSummary(
            node_id=node.node_id,
            result_sha256=("a" * 63) + str(node.ordinal + 1),
            evidence_sha256=("b" * 63) + str(node.ordinal + 1),
            disposition=EvidenceDisposition.SUPPORTIVE,
            confidence=0.9,
            information_gain=0.8,
            uncertainty_remaining=0.2,
            novelty_observed=0.7,
            evidence_strength=0.9,
            redundancy_observed=0.1,
        )
        for node in graph.nodes
        if node.ordinal in ordinals
    )


def run_cycle(**overrides):
    p, g, s, estimates = stack()
    kwargs = dict(
        program=p,
        graph=g,
        signals=s,
        evidence_summaries=evidence_for(g),
        cycle_policy=ResearchCyclePolicy(max_cycles=10),
        selection_policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
        scheduling_estimates=estimates,
        scheduling_budget=PortfolioSchedulingBudget(
            max_total_runs=10,
            max_parallel_campaigns=3,
        ),
        replanning_policy=PortfolioReplanningPolicy(
            minimum_remaining_score=0.0,
        ),
    )
    kwargs.update(overrides)
    updated, result = AutonomousResearchCycleOrchestrator().run_cycle(
        **kwargs
    )
    return p, g, s, updated, result


def test_cycle_result_sha():
    *_, result = run_cycle()
    assert len(result.result_sha256) == 64


def test_cycle_record_sha():
    *_, result = run_cycle()
    assert len(result.record.cycle_sha256) == 64


def test_cycle_continue():
    *_, result = run_cycle()
    assert result.record.termination is ResearchCycleTermination.CONTINUE


def test_cycle_completed_node_provenance():
    p, g, s, updated, result = run_cycle()
    assert result.record.completed_node_ids == (g.nodes[0].node_id,)


def test_cycle_retires_completed():
    p, g, s, updated, result = run_cycle()
    assert g.nodes[0].node_id in result.retired_node_ids


def test_cycle_keeps_remaining():
    p, g, s, updated, result = run_cycle()
    assert set(result.active_node_ids) == {
        g.nodes[1].node_id,
        g.nodes[2].node_id,
    }


def test_executable_is_intersection():
    p, g, s, updated, result = run_cycle()
    assert set(result.record.executable_node_ids).issubset(
        set(result.record.selected_node_ids)
    )
    assert set(result.record.executable_node_ids).issubset(
        set(result.record.scheduled_node_ids)
    )


def test_feedback_unlocks_dependency():
    p, g, s, updated, result = run_cycle()
    downstream = g.dependencies[0].downstream_node_id
    assert downstream in result.record.selected_node_ids


def test_cycle_deterministic():
    *_, a = run_cycle()
    *_, b = run_cycle()
    assert a.result_sha256 == b.result_sha256


def test_custom_cycle_id_not_identity():
    *_, a = run_cycle(cycle_id="A")
    *_, b = run_cycle(cycle_id="B")
    assert a.result_sha256 == b.result_sha256


def test_previous_cycle_hash_changes_identity():
    *_, a = run_cycle(previous_cycle_sha256="a" * 64)
    *_, b = run_cycle(previous_cycle_sha256="b" * 64)
    assert a.result_sha256 != b.result_sha256


def test_cycle_index_changes_identity():
    *_, a = run_cycle(cycle_index=0)
    *_, b = run_cycle(cycle_index=1)
    assert a.result_sha256 != b.result_sha256


def test_max_cycles_terminates():
    *_, result = run_cycle(
        cycle_index=0,
        cycle_policy=ResearchCyclePolicy(max_cycles=1),
    )
    assert (
        result.record.termination
        is ResearchCycleTermination.MAX_CYCLES_REACHED
    )


def test_no_executable_terminates():
    p, g, s, estimates = stack()
    updated, result = AutonomousResearchCycleOrchestrator().run_cycle(
        program=p,
        graph=g,
        signals=s,
        evidence_summaries=(),
        cycle_policy=ResearchCyclePolicy(
            max_cycles=10,
            stop_when_no_executable=True,
        ),
        selection_policy=CampaignSelectionPolicy(
            minimum_score=100.0,
            max_selected_campaigns=3,
        ),
        scheduling_estimates=estimates,
        scheduling_budget=PortfolioSchedulingBudget(
            max_total_runs=10,
            max_parallel_campaigns=3,
        ),
    )
    assert (
        result.record.termination
        is ResearchCycleTermination.NO_EXECUTABLE_CAMPAIGNS
    )


def test_no_active_terminates():
    p, g, s, estimates = stack()
    updated, result = AutonomousResearchCycleOrchestrator().run_cycle(
        program=p,
        graph=g,
        signals=s,
        evidence_summaries=evidence_for(g, ordinals=(0, 1, 2)),
        cycle_policy=ResearchCyclePolicy(
            max_cycles=10,
            stop_when_no_active=True,
        ),
        selection_policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
        scheduling_estimates=estimates,
        scheduling_budget=PortfolioSchedulingBudget(
            max_total_runs=10,
            max_parallel_campaigns=3,
        ),
    )
    assert (
        result.record.termination
        is ResearchCycleTermination.NO_ACTIVE_CAMPAIGNS
    )


def test_policy_sha_bound():
    *_, result = run_cycle()
    assert len(result.policy_sha256) == 64


def test_updated_signal_hashes_for_all_nodes():
    p, g, s, updated, result = run_cycle()
    assert {
        node_id
        for node_id, _ in result.updated_signal_sha256s
    } == {
        node.node_id
        for node in g.nodes
    }


def test_updated_signals_returned():
    p, g, s, updated, result = run_cycle()
    assert len(updated) == len(g.nodes)


def test_evidence_updates_signal():
    p, g, s, updated, result = run_cycle()
    assert updated[0].signal_sha256 != s[0].signal_sha256


def test_non_evidence_signal_unchanged():
    p, g, s, updated, result = run_cycle()
    assert updated[1].signal_sha256 == s[1].signal_sha256


def test_program_identity_preserved():
    p, g, s, updated, result = run_cycle()
    assert result.program_sha256 == p.program_sha256


def test_portfolio_identity_preserved():
    p, g, s, updated, result = run_cycle()
    assert result.portfolio_sha256 == g.portfolio_sha256


def test_wrong_program_rejected():
    p, g, s, estimates = stack()
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=replace(p, program_id="OTHER"),
            graph=g,
            signals=s,
            evidence_summaries=(),
            scheduling_estimates=estimates,
        )


def test_missing_signal_rejected():
    p, g, s, estimates = stack()
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=p,
            graph=g,
            signals=s[:-1],
            evidence_summaries=(),
            scheduling_estimates=estimates,
        )


def test_duplicate_signal_rejected():
    p, g, s, estimates = stack()
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=p,
            graph=g,
            signals=s + (s[0],),
            evidence_summaries=(),
            scheduling_estimates=estimates,
        )


def test_unknown_evidence_rejected():
    p, g, s, estimates = stack()
    bad = CampaignEvidenceSummary(
        node_id="UNKNOWN",
        result_sha256="a" * 64,
        evidence_sha256="b" * 64,
        disposition=EvidenceDisposition.INCONCLUSIVE,
        confidence=0.5,
        information_gain=0.5,
        uncertainty_remaining=0.5,
        novelty_observed=0.5,
        evidence_strength=0.5,
        redundancy_observed=0.5,
    )
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=p,
            graph=g,
            signals=s,
            evidence_summaries=(bad,),
            scheduling_estimates=estimates,
        )


def test_duplicate_evidence_rejected():
    p, g, s, estimates = stack()
    evidence = evidence_for(g)
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=p,
            graph=g,
            signals=s,
            evidence_summaries=evidence + evidence,
            scheduling_estimates=estimates,
        )


def test_bad_cycle_policy_rejected():
    p, g, s, estimates = stack()
    with pytest.raises(ValidationError):
        AutonomousResearchCycleOrchestrator().run_cycle(
            program=p,
            graph=g,
            signals=s,
            evidence_summaries=(),
            scheduling_estimates=estimates,
            cycle_policy="bad",
        )


def test_max_cycles_positive():
    with pytest.raises(ValidationError):
        ResearchCyclePolicy(max_cycles=0)


def test_result_to_dict():
    *_, result = run_cycle()
    assert result.to_dict()["result_sha256"] == result.result_sha256


def test_record_to_dict():
    *_, result = run_cycle()
    assert (
        result.record.to_dict()["cycle_sha256"]
        == result.record.cycle_sha256
    )


def test_graph_not_mutated():
    p, g, s, estimates = stack()
    before = g.portfolio_sha256
    AutonomousResearchCycleOrchestrator().run_cycle(
        program=p,
        graph=g,
        signals=s,
        evidence_summaries=evidence_for(g),
        scheduling_estimates=estimates,
    )
    assert g.portfolio_sha256 == before


def test_program_not_mutated():
    p, g, s, estimates = stack()
    before = p.program_sha256
    AutonomousResearchCycleOrchestrator().run_cycle(
        program=p,
        graph=g,
        signals=s,
        evidence_summaries=evidence_for(g),
        scheduling_estimates=estimates,
    )
    assert p.program_sha256 == before
