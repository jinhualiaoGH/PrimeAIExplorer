from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    AdaptivePortfolioReplanner,
    AutonomousCampaignSelector,
    CampaignDecisionSignal,
    CampaignEvidenceSummary,
    CampaignPortfolioMaterializer,
    CampaignSelectionPolicy,
    CampaignTemplateRef,
    CriterionDirection,
    EvidenceDisposition,
    EvidenceFeedbackEngine,
    ObjectiveCampaignBinding,
    PortfolioPlanDependency,
    PortfolioReplanningPolicy,
    ReplanDecision,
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
        program_id="PROGRAM-L6",
        title="L6 adaptive replanning",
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
                1: 0.5,
                2: 0.4,
            }[node.ordinal],
            uncertainty_reduction=0.5,
            novelty_value=0.5,
            evidence_value=0.5,
            redundancy_penalty=0.1,
        )
        for node in graph.nodes
    )

    evidence = (
        CampaignEvidenceSummary(
            node_id=graph.nodes[0].node_id,
            result_sha256="a" * 64,
            evidence_sha256="b" * 64,
            disposition=EvidenceDisposition.SUPPORTIVE,
            confidence=0.95,
            information_gain=0.9,
            uncertainty_remaining=0.1,
            novelty_observed=0.8,
            evidence_strength=0.9,
            redundancy_observed=0.1,
        ),
    )

    updated, feedback = EvidenceFeedbackEngine().update(
        program=program,
        graph=graph,
        previous_signals=signals,
        evidence_summaries=evidence,
    )

    selection = AutonomousCampaignSelector().select(
        program=program,
        graph=graph,
        signals=updated,
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
        completed_node_ids=feedback.completed_node_ids,
    )

    return program, graph, feedback, selection


def test_revision_sha():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert len(result.revision_sha256) == 64


def test_completed_node_retired():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert g.nodes[0].node_id in result.retired_node_ids


def test_completed_record_decision():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    record = next(
        item
        for item in result.records
        if item.node_id == g.nodes[0].node_id
    )
    assert record.decision is ReplanDecision.COMPLETE


def test_remaining_nodes_active():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert set(result.active_node_ids) == {
        g.nodes[1].node_id,
        g.nodes[2].node_id,
    }


def test_keep_completed_when_policy_false():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=PortfolioReplanningPolicy(
            retire_completed=False,
        ),
    )
    assert g.nodes[0].node_id in result.active_node_ids


def test_low_value_retired():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=PortfolioReplanningPolicy(
            minimum_remaining_score=2.5,
        ),
    )
    low = g.nodes[2].node_id
    assert low in result.retired_node_ids


def test_low_value_record():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=PortfolioReplanningPolicy(
            minimum_remaining_score=2.5,
        ),
    )
    low = g.nodes[2].node_id
    record = next(
        item
        for item in result.records
        if item.node_id == low
    )
    assert record.decision is ReplanDecision.RETIRE_LOW_VALUE


def test_revision_deterministic():
    p, g, f, s = stack()
    engine = AdaptivePortfolioReplanner()
    a = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    b = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert a.revision_sha256 == b.revision_sha256


def test_custom_revision_id_not_identity():
    p, g, f, s = stack()
    engine = AdaptivePortfolioReplanner()
    a = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        revision_id="A",
    )
    b = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        revision_id="B",
    )
    assert a.revision_sha256 == b.revision_sha256


def test_policy_changes_revision_identity():
    p, g, f, s = stack()
    engine = AdaptivePortfolioReplanner()
    a = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    b = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=PortfolioReplanningPolicy(
            minimum_remaining_score=2.5,
        ),
    )
    assert a.revision_sha256 != b.revision_sha256


def test_feedback_provenance_preserved():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert result.feedback_sha256 == f.feedback_sha256


def test_selection_provenance_preserved():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert result.selection_sha256 == s.selection_sha256


def test_source_portfolio_preserved():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert result.source_portfolio_sha256 == g.portfolio_sha256


def test_program_identity_preserved():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert result.program_sha256 == p.program_sha256


def test_result_to_dict():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert (
        result.to_dict()["revision_sha256"]
        == result.revision_sha256
    )


def test_graph_not_mutated():
    p, g, f, s = stack()
    before = g.portfolio_sha256
    AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert g.portfolio_sha256 == before


def test_program_not_mutated():
    p, g, f, s = stack()
    before = p.program_sha256
    AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert p.program_sha256 == before


def test_completed_nodes_match_feedback():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert result.completed_node_ids == f.completed_node_ids


def test_wrong_program_rejected():
    p, g, f, s = stack()
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=replace(p, program_id="OTHER"),
            graph=g,
            feedback=f,
            selection=s,
        )


def test_wrong_feedback_program_rejected():
    p, g, f, s = stack()
    bad = replace(f, program_id="OTHER")
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=bad,
            selection=s,
        )


def test_wrong_feedback_portfolio_rejected():
    p, g, f, s = stack()
    bad = replace(f, portfolio_sha256="f" * 64)
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=bad,
            selection=s,
        )


def test_wrong_selection_program_rejected():
    p, g, f, s = stack()
    bad = replace(s, program_id="OTHER")
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=f,
            selection=bad,
        )


def test_wrong_selection_portfolio_rejected():
    p, g, f, s = stack()
    bad = replace(s, portfolio_sha256="f" * 64)
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=f,
            selection=bad,
        )


def test_completed_provenance_mismatch_rejected():
    p, g, f, s = stack()
    bad = replace(
        s,
        completed_node_ids=(),
    )
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=f,
            selection=bad,
        )


def test_wrong_policy_type_rejected():
    p, g, f, s = stack()
    with pytest.raises(ValidationError):
        AdaptivePortfolioReplanner().replan(
            program=p,
            graph=g,
            feedback=f,
            selection=s,
            policy="bad",
        )


def test_negative_threshold_rejected():
    with pytest.raises(ValidationError):
        PortfolioReplanningPolicy(
            minimum_remaining_score=-0.1,
        )


def test_active_retired_disjoint():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert not (
        set(result.active_node_ids)
        & set(result.retired_node_ids)
    )


def test_records_account_for_every_node():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    assert {
        item.node_id
        for item in result.records
    } == {
        item.node_id
        for item in g.nodes
    }


def test_revision_policy_sha():
    p, g, f, s = stack()
    policy = PortfolioReplanningPolicy(
        minimum_remaining_score=1.0,
    )
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=policy,
    )
    assert result.policy_sha256 == policy.policy_sha256


def test_threshold_can_retire_all_remaining():
    p, g, f, s = stack()
    result = AdaptivePortfolioReplanner().replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
        policy=PortfolioReplanningPolicy(
            minimum_remaining_score=10.0,
        ),
    )
    assert result.active_node_ids == ()


def test_revision_identity_changes_with_selection():
    p, g, f, s = stack()
    changed = replace(
        s,
        records=tuple(
            replace(item, total_score=item.total_score + 0.1)
            for item in s.records
        ),
    )
    engine = AdaptivePortfolioReplanner()
    a = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=s,
    )
    b = engine.replan(
        program=p,
        graph=g,
        feedback=f,
        selection=changed,
    )
    assert a.revision_sha256 != b.revision_sha256
