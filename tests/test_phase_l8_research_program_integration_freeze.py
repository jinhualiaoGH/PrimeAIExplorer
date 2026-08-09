from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
import research_program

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
    PhaseLArchitectureFreezer,
    PortfolioPlanDependency,
    PortfolioReplanningPolicy,
    PortfolioSchedulingBudget,
    ResearchCyclePolicy,
    ResearchObjective,
    ResearchPortfolioPlanner,
    ResearchPriority,
    ResearchProgramArchitectureSnapshot,
    ResearchProgramDefinition,
    ResearchQuestion,
    ResourceEnvelope,
    SuccessCriterion,
    validate_cycle_lineage,
    validate_phase_l_public_api,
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


def base_stack():
    program = ResearchProgramDefinition(
        program_id="PROGRAM-L8",
        title="Phase L integration freeze",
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


def evidence_for(graph, ordinal):
    node = graph.nodes[ordinal]
    return (
        CampaignEvidenceSummary(
            node_id=node.node_id,
            result_sha256=("a" * 63) + str(ordinal + 1),
            evidence_sha256=("b" * 63) + str(ordinal + 1),
            disposition=EvidenceDisposition.SUPPORTIVE,
            confidence=0.9,
            information_gain=0.8,
            uncertainty_remaining=0.2,
            novelty_observed=0.7,
            evidence_strength=0.9,
            redundancy_observed=0.1,
        ),
    )


def run_two_cycles():
    p, g, signals, estimates = base_stack()
    engine = AutonomousResearchCycleOrchestrator()

    signals_1, cycle_0 = engine.run_cycle(
        program=p,
        graph=g,
        signals=signals,
        evidence_summaries=evidence_for(g, 0),
        cycle_index=0,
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

    signals_2, cycle_1 = engine.run_cycle(
        program=p,
        graph=g,
        signals=signals_1,
        evidence_summaries=evidence_for(g, 1),
        cycle_index=1,
        previous_cycle_sha256=cycle_0.record.cycle_sha256,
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

    return p, g, signals, signals_1, signals_2, cycle_0, cycle_1


def test_public_api_freeze():
    validate_phase_l_public_api(research_program)


def test_two_cycle_lineage():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c1.record.previous_cycle_sha256 == c0.record.cycle_sha256


def test_two_cycle_lineage_validation():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    validate_cycle_lineage(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )


def test_cycle_indexes_contiguous():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c0.record.cycle_index == 0
    assert c1.record.cycle_index == 1


def test_program_identity_stable():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c0.program_sha256 == p.program_sha256
    assert c1.program_sha256 == p.program_sha256


def test_portfolio_identity_stable():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c0.portfolio_sha256 == g.portfolio_sha256
    assert c1.portfolio_sha256 == g.portfolio_sha256


def test_source_graph_not_mutated():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert g.portfolio_sha256 == c0.portfolio_sha256
    assert g.portfolio_sha256 == c1.portfolio_sha256


def test_signal_evolution_across_cycles():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert s1[0].signal_sha256 != s0[0].signal_sha256
    assert s2[1].signal_sha256 != s1[1].signal_sha256


def test_cycle_hashes_distinct():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c0.record.cycle_sha256 != c1.record.cycle_sha256


def test_cycle_result_hashes_distinct():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert c0.result_sha256 != c1.result_sha256


def test_snapshot_type():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert isinstance(
        snapshot,
        ResearchProgramArchitectureSnapshot,
    )


def test_snapshot_sha():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert len(snapshot.snapshot_sha256) == 64


def test_snapshot_cycle_sha_chain():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert snapshot.cycle_sha256s == (
        c0.record.cycle_sha256,
        c1.record.cycle_sha256,
    )


def test_snapshot_result_sha_chain():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert snapshot.cycle_result_sha256s == (
        c0.result_sha256,
        c1.result_sha256,
    )


def test_snapshot_final_state():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert snapshot.final_active_node_ids == c1.active_node_ids
    assert snapshot.final_retired_node_ids == c1.retired_node_ids


def test_snapshot_deterministic():
    a = run_two_cycles()
    b = run_two_cycles()
    pa, ga, *_, c0a, c1a = a
    pb, gb, *_, c0b, c1b = b

    sa = PhaseLArchitectureFreezer().freeze(
        program=pa,
        graph=ga,
        cycles=(c0a, c1a),
    )
    sb = PhaseLArchitectureFreezer().freeze(
        program=pb,
        graph=gb,
        cycles=(c0b, c1b),
    )

    assert sa.snapshot_sha256 == sb.snapshot_sha256


def test_snapshot_to_dict():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert (
        snapshot.to_dict()["snapshot_sha256"]
        == snapshot.snapshot_sha256
    )


def test_empty_cycles_rejected():
    p, g, *_ = base_stack()
    with pytest.raises(ValidationError):
        PhaseLArchitectureFreezer().freeze(
            program=p,
            graph=g,
            cycles=(),
        )


def test_cycle_index_gap_rejected():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    bad = replace(
        c1,
        record=replace(
            c1.record,
            cycle_index=2,
        ),
    )
    with pytest.raises(ValidationError):
        validate_cycle_lineage(
            program=p,
            graph=g,
            cycles=(c0, bad),
        )


def test_previous_cycle_sha_mismatch_rejected():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    bad = replace(
        c1,
        record=replace(
            c1.record,
            previous_cycle_sha256="f" * 64,
        ),
    )
    with pytest.raises(ValidationError):
        validate_cycle_lineage(
            program=p,
            graph=g,
            cycles=(c0, bad),
        )


def test_wrong_program_rejected():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    wrong = replace(p, program_id="OTHER")
    with pytest.raises(ValidationError):
        PhaseLArchitectureFreezer().freeze(
            program=wrong,
            graph=g,
            cycles=(c0, c1),
        )


def test_wrong_cycle_program_rejected():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    bad = replace(c1, program_id="OTHER")
    with pytest.raises(ValidationError):
        validate_cycle_lineage(
            program=p,
            graph=g,
            cycles=(c0, bad),
        )


def test_wrong_cycle_portfolio_rejected():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    bad = replace(c1, portfolio_sha256="f" * 64)
    with pytest.raises(ValidationError):
        validate_cycle_lineage(
            program=p,
            graph=g,
            cycles=(c0, bad),
        )


def test_snapshot_active_retired_disjoint():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    snapshot = PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert not (
        set(snapshot.final_active_node_ids)
        & set(snapshot.final_retired_node_ids)
    )


def test_cycle0_retired_provenance():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert g.nodes[0].node_id in c0.retired_node_ids


def test_cycle1_retired_provenance():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    assert g.nodes[1].node_id in c1.retired_node_ids


def test_cycle1_dependency_remains_auditable():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    downstream = g.dependencies[0].downstream_node_id
    assert downstream in {
        item.node_id
        for item in g.nodes
    }


def test_architecture_freeze_does_not_mutate_program():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    before = p.program_sha256
    PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert p.program_sha256 == before


def test_architecture_freeze_does_not_mutate_graph():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    before = g.portfolio_sha256
    PhaseLArchitectureFreezer().freeze(
        program=p,
        graph=g,
        cycles=(c0, c1),
    )
    assert g.portfolio_sha256 == before


def test_full_phase_l_hash_chain_is_present():
    p, g, s0, s1, s2, c0, c1 = run_two_cycles()
    for cycle in (c0, c1):
        assert len(cycle.record.schedule_sha256) == 64
        assert len(cycle.record.selection_sha256) == 64
        assert len(cycle.record.feedback_sha256) == 64
        assert len(cycle.record.revision_sha256) == 64
        assert len(cycle.record.cycle_sha256) == 64
        assert len(cycle.result_sha256) == 64


def test_public_api_contains_l1_l8_boundary():
    required = (
        "ResearchProgramDefinition",
        "ResearchPortfolioPlanner",
        "CampaignPortfolioMaterializer",
        "BudgetAwarePortfolioScheduler",
        "AutonomousCampaignSelector",
        "EvidenceFeedbackEngine",
        "AdaptivePortfolioReplanner",
        "AutonomousResearchCycleOrchestrator",
        "PhaseLArchitectureFreezer",
    )
    for name in required:
        assert hasattr(research_program, name)
        assert name in research_program.__all__
