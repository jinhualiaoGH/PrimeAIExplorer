from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    AutonomousCampaignSelector,
    CampaignDecisionSignal,
    CampaignPortfolioMaterializer,
    CampaignSelectionDecision,
    CampaignSelectionPolicy,
    CampaignTemplateRef,
    CriterionDirection,
    ObjectiveCampaignBinding,
    PortfolioPlanDependency,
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
                0.80,
            ),
        ),
        priority=priority,
    )


def program():
    return ResearchProgramDefinition(
        program_id="PROGRAM-L4",
        title="L4 autonomous selection",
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


def graph_for(*, dependency=False):
    p = program()

    bindings = (
        ObjectiveCampaignBinding(
            "OBJ-A",
            "TPL-A",
            "1",
        ),
        ObjectiveCampaignBinding(
            "OBJ-B",
            "TPL-A",
            "1",
        ),
        ObjectiveCampaignBinding(
            "OBJ-C",
            "TPL-A",
            "1",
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

    return p, graph


def signals(graph):
    values = {
        0: (0.90, 0.80, 0.70, 0.80, 0.10),
        1: (0.70, 0.60, 0.60, 0.70, 0.10),
        2: (0.60, 0.50, 0.90, 0.60, 0.20),
    }

    return tuple(
        CampaignDecisionSignal(
            node_id=node.node_id,
            expected_information_gain=values[node.ordinal][0],
            uncertainty_reduction=values[node.ordinal][1],
            novelty_value=values[node.ordinal][2],
            evidence_value=values[node.ordinal][3],
            redundancy_penalty=values[node.ordinal][4],
        )
        for node in graph.nodes
    )


def test_signal_sha():
    _, graph = graph_for()
    assert len(signals(graph)[0].signal_sha256) == 64


def test_policy_sha():
    assert len(CampaignSelectionPolicy().policy_sha256) == 64


def test_default_selects_one():
    p, graph = graph_for()
    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )
    assert len(result.selected_node_ids) == 1


def test_highest_scoring_selected():
    p, graph = graph_for()
    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )
    assert result.selected_node_ids == (graph.nodes[0].node_id,)


def test_selection_sha():
    p, graph = graph_for()
    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )
    assert len(result.selection_sha256) == 64


def test_selection_deterministic():
    p, graph = graph_for()
    values = signals(graph)
    selector = AutonomousCampaignSelector()

    a = selector.select(
        program=p,
        graph=graph,
        signals=values,
    )
    b = selector.select(
        program=p,
        graph=graph,
        signals=tuple(reversed(values)),
    )

    assert a.selection_sha256 == b.selection_sha256


def test_custom_selection_id_not_identity():
    p, graph = graph_for()
    values = signals(graph)
    selector = AutonomousCampaignSelector()

    a = selector.select(
        program=p,
        graph=graph,
        signals=values,
        selection_id="A",
    )
    b = selector.select(
        program=p,
        graph=graph,
        signals=values,
        selection_id="B",
    )

    assert a.selection_sha256 == b.selection_sha256


def test_max_selection_limit():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=2,
        ),
    )

    assert len(result.selected_node_ids) == 2


def test_threshold_rejects():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            minimum_score=10.0,
            max_selected_campaigns=3,
        ),
    )

    assert all(
        item.decision
        is CampaignSelectionDecision.REJECTED_THRESHOLD
        for item in result.records
    )


def test_limit_rejects_remaining():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=1,
        ),
    )

    assert sum(
        item.decision
        is CampaignSelectionDecision.REJECTED_LIMIT
        for item in result.records
    ) == 2


def test_dependency_blocked_when_incomplete():
    p, graph = graph_for(dependency=True)

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
    )

    downstream = graph.dependencies[0].downstream_node_id

    record = next(
        item
        for item in result.records
        if item.node_id == downstream
    )

    assert (
        record.decision
        is CampaignSelectionDecision.BLOCKED_DEPENDENCY
    )


def test_dependency_eligible_when_completed():
    p, graph = graph_for(dependency=True)
    upstream = graph.dependencies[0].upstream_node_id

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
        completed_node_ids=(upstream,),
    )

    downstream = graph.dependencies[0].downstream_node_id
    record = next(
        item
        for item in result.records
        if item.node_id == downstream
    )

    assert (
        record.decision
        is CampaignSelectionDecision.SELECTED
    )


def test_completed_order_invariant():
    p, graph = graph_for()
    completed = (
        graph.nodes[0].node_id,
        graph.nodes[1].node_id,
    )
    selector = AutonomousCampaignSelector()

    a = selector.select(
        program=p,
        graph=graph,
        signals=signals(graph),
        completed_node_ids=completed,
    )
    b = selector.select(
        program=p,
        graph=graph,
        signals=signals(graph),
        completed_node_ids=tuple(reversed(completed)),
    )

    assert a.selection_sha256 == b.selection_sha256


def test_unknown_completed_rejected():
    p, graph = graph_for()

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=p,
            graph=graph,
            signals=signals(graph),
            completed_node_ids=("UNKNOWN",),
        )


def test_missing_signal_rejected():
    p, graph = graph_for()

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=p,
            graph=graph,
            signals=signals(graph)[:-1],
        )


def test_extra_signal_rejected():
    p, graph = graph_for()

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=p,
            graph=graph,
            signals=signals(graph)
            + (
                CampaignDecisionSignal(
                    "UNKNOWN",
                    0.5,
                    0.5,
                    0.5,
                    0.5,
                ),
            ),
        )


def test_duplicate_signal_rejected():
    p, graph = graph_for()
    values = signals(graph)

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=p,
            graph=graph,
            signals=values + (values[0],),
        )


def test_signal_bounds_low():
    with pytest.raises(ValidationError):
        CampaignDecisionSignal(
            "NODE",
            -0.1,
            0.5,
            0.5,
            0.5,
        )


def test_signal_bounds_high():
    with pytest.raises(ValidationError):
        CampaignDecisionSignal(
            "NODE",
            1.1,
            0.5,
            0.5,
            0.5,
        )


def test_policy_limit_positive():
    with pytest.raises(ValidationError):
        CampaignSelectionPolicy(
            max_selected_campaigns=0,
        )


def test_policy_negative_weight_rejected():
    with pytest.raises(ValidationError):
        CampaignSelectionPolicy(
            novelty_weight=-1.0,
        )


def test_policy_changes_selection_identity():
    p, graph = graph_for()
    values = signals(graph)
    selector = AutonomousCampaignSelector()

    a = selector.select(
        program=p,
        graph=graph,
        signals=values,
        policy=CampaignSelectionPolicy(
            novelty_weight=1.0,
        ),
    )
    b = selector.select(
        program=p,
        graph=graph,
        signals=values,
        policy=CampaignSelectionPolicy(
            novelty_weight=2.0,
        ),
    )

    assert a.selection_sha256 != b.selection_sha256


def test_signal_changes_selection_identity():
    p, graph = graph_for()
    values = signals(graph)

    modified = tuple(
        replace(
            item,
            expected_information_gain=0.1,
        )
        if item.node_id == graph.nodes[0].node_id
        else item
        for item in values
    )

    selector = AutonomousCampaignSelector()

    a = selector.select(
        program=p,
        graph=graph,
        signals=values,
    )
    b = selector.select(
        program=p,
        graph=graph,
        signals=modified,
    )

    assert a.selection_sha256 != b.selection_sha256


def test_priority_contributes_to_score():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
        policy=CampaignSelectionPolicy(
            objective_priority_weight=10.0,
            information_gain_weight=0.0,
            uncertainty_reduction_weight=0.0,
            novelty_weight=0.0,
            evidence_value_weight=0.0,
            redundancy_penalty_weight=0.0,
        ),
    )

    assert result.selected_node_ids == (graph.nodes[0].node_id,)


def test_redundancy_penalty_reduces_score():
    p, graph = graph_for()
    base = signals(graph)

    high_penalty = tuple(
        replace(
            item,
            redundancy_penalty=1.0,
        )
        if item.node_id == graph.nodes[0].node_id
        else item
        for item in base
    )

    policy = CampaignSelectionPolicy(
        max_selected_campaigns=1,
        redundancy_penalty_weight=10.0,
    )

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=high_penalty,
        policy=policy,
    )

    assert result.selected_node_ids != (graph.nodes[0].node_id,)


def test_result_accounts_for_every_node():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )

    assert {
        item.node_id
        for item in result.records
    } == {
        item.node_id
        for item in graph.nodes
    }


def test_scores_account_for_every_node():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )

    assert {
        item.node_id
        for item in result.scores
    } == {
        item.node_id
        for item in graph.nodes
    }


def test_result_to_dict():
    p, graph = graph_for()

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )

    assert (
        result.to_dict()["selection_sha256"]
        == result.selection_sha256
    )


def test_graph_identity_not_mutated():
    p, graph = graph_for()
    before = graph.portfolio_sha256

    AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )

    assert graph.portfolio_sha256 == before


def test_program_identity_not_mutated():
    p, graph = graph_for()
    before = p.program_sha256

    AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=signals(graph),
    )

    assert p.program_sha256 == before


def test_wrong_program_rejected():
    p, graph = graph_for()
    wrong = replace(
        p,
        program_id="OTHER",
    )

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=wrong,
            graph=graph,
            signals=signals(graph),
        )


def test_wrong_policy_type_rejected():
    p, graph = graph_for()

    with pytest.raises(ValidationError):
        AutonomousCampaignSelector().select(
            program=p,
            graph=graph,
            signals=signals(graph),
            policy="bad",
        )


def test_tie_breaking_deterministic():
    p, graph = graph_for()

    equal_signals = tuple(
        CampaignDecisionSignal(
            node.node_id,
            0.5,
            0.5,
            0.5,
            0.5,
            0.0,
        )
        for node in graph.nodes
    )

    policy = CampaignSelectionPolicy(
        max_selected_campaigns=3,
        objective_priority_weight=0.0,
    )

    result = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=equal_signals,
        policy=policy,
    )

    assert [
        item.node_id
        for item in result.records
    ] == [
        item.node_id
        for item in graph.nodes
    ]
