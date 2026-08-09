from dataclasses import replace

import pytest

from kernel.exceptions import ValidationError
from research_program import (
    AutonomousCampaignSelector,
    CampaignDecisionSignal,
    CampaignEvidenceSummary,
    CampaignPortfolioMaterializer,
    CampaignSelectionPolicy,
    CampaignTemplateRef,
    CriterionDirection,
    EvidenceDisposition,
    EvidenceFeedbackEngine,
    FeedbackUpdatePolicy,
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
                0.8,
            ),
        ),
        priority=priority,
    )


def program():
    return ResearchProgramDefinition(
        program_id="PROGRAM-L5",
        title="L5 evidence feedback",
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


def graph_for():
    p = program()
    bindings = (
        ObjectiveCampaignBinding("OBJ-A", "TPL-A", "1"),
        ObjectiveCampaignBinding("OBJ-B", "TPL-A", "1"),
        ObjectiveCampaignBinding("OBJ-C", "TPL-A", "1"),
    )
    planner = ResearchPortfolioPlanner()
    base = planner.build_plan(p, bindings=bindings)
    dependency = PortfolioPlanDependency(
        base.items[0].plan_item_id,
        base.items[2].plan_item_id,
    )
    plan = planner.build_plan(
        p,
        bindings=bindings,
        dependencies=(dependency,),
    )
    graph = CampaignPortfolioMaterializer().materialize(
        program=p,
        plan=plan,
    )
    return p, graph


def signals(graph):
    return tuple(
        CampaignDecisionSignal(
            node_id=node.node_id,
            expected_information_gain=0.5,
            uncertainty_reduction=0.5,
            novelty_value=0.5,
            evidence_value=0.5,
            redundancy_penalty=0.1,
        )
        for node in graph.nodes
    )


def evidence_for(graph, ordinals=(0,)):
    return tuple(
        CampaignEvidenceSummary(
            node_id=node.node_id,
            result_sha256=("a" * 63) + str((node.ordinal + 1) % 10),
            evidence_sha256=("b" * 63) + str((node.ordinal + 1) % 10),
            disposition=EvidenceDisposition.SUPPORTIVE,
            confidence=0.9,
            information_gain=0.8,
            uncertainty_remaining=0.2,
            novelty_observed=0.7,
            evidence_strength=0.9,
            redundancy_observed=0.2,
        )
        for node in graph.nodes
        if node.ordinal in ordinals
    )


def test_evidence_summary_sha():
    _, graph = graph_for()
    assert len(evidence_for(graph)[0].summary_sha256) == 64


def test_feedback_policy_sha():
    assert len(FeedbackUpdatePolicy().policy_sha256) == 64


def test_update_returns_all_signals():
    p, graph = graph_for()
    updated, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    assert len(updated) == len(graph.nodes)


def test_only_evidence_node_changes():
    p, graph = graph_for()
    previous = signals(graph)
    updated, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence_for(graph),
    )
    assert updated[0].signal_sha256 != previous[0].signal_sha256
    assert updated[1].signal_sha256 == previous[1].signal_sha256
    assert updated[2].signal_sha256 == previous[2].signal_sha256


def test_completed_nodes_come_from_evidence():
    p, graph = graph_for()
    _, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph, ordinals=(0, 1)),
    )
    assert set(result.completed_node_ids) == {
        graph.nodes[0].node_id,
        graph.nodes[1].node_id,
    }


def test_feedback_sha():
    p, graph = graph_for()
    _, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    assert len(result.feedback_sha256) == 64


def test_feedback_deterministic():
    p, graph = graph_for()
    previous = signals(graph)
    evidence = evidence_for(graph, ordinals=(0, 1))
    engine = EvidenceFeedbackEngine()
    _, a = engine.update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence,
    )
    _, b = engine.update(
        program=p,
        graph=graph,
        previous_signals=tuple(reversed(previous)),
        evidence_summaries=tuple(reversed(evidence)),
    )
    assert a.feedback_sha256 == b.feedback_sha256


def test_custom_feedback_id_not_identity():
    p, graph = graph_for()
    previous = signals(graph)
    evidence = evidence_for(graph)
    engine = EvidenceFeedbackEngine()
    _, a = engine.update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence,
        feedback_id="A",
    )
    _, b = engine.update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence,
        feedback_id="B",
    )
    assert a.feedback_sha256 == b.feedback_sha256


def test_retention_zero_preserves_previous():
    p, graph = graph_for()
    previous = signals(graph)
    updated, _ = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence_for(graph),
        policy=FeedbackUpdatePolicy(
            information_gain_retention=0.0,
            uncertainty_retention=0.0,
            novelty_retention=0.0,
            evidence_retention=0.0,
            redundancy_retention=0.0,
        ),
    )
    assert updated[0].signal_sha256 == previous[0].signal_sha256


def test_retention_one_uses_observed_values():
    p, graph = graph_for()
    updated, _ = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    first = updated[0]
    assert first.expected_information_gain == 0.8
    assert first.uncertainty_reduction == 0.8
    assert first.novelty_value == 0.7
    assert first.evidence_value == 0.9
    assert first.redundancy_penalty == 0.2


def test_partial_retention_blends():
    p, graph = graph_for()
    updated, _ = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
        policy=FeedbackUpdatePolicy(
            information_gain_retention=0.5,
            uncertainty_retention=0.5,
            novelty_retention=0.5,
            evidence_retention=0.5,
            redundancy_retention=0.5,
        ),
    )
    first = updated[0]
    assert first.expected_information_gain == pytest.approx(0.65)
    assert first.uncertainty_reduction == pytest.approx(0.65)
    assert first.novelty_value == pytest.approx(0.60)
    assert first.evidence_value == pytest.approx(0.70)
    assert first.redundancy_penalty == pytest.approx(0.15)


def test_missing_previous_signal_rejected():
    p, graph = graph_for()
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=signals(graph)[:-1],
            evidence_summaries=evidence_for(graph),
        )


def test_extra_previous_signal_rejected():
    p, graph = graph_for()
    previous = signals(graph) + (
        CampaignDecisionSignal(
            "UNKNOWN",
            0.5,
            0.5,
            0.5,
            0.5,
            0.1,
        ),
    )
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=previous,
            evidence_summaries=evidence_for(graph),
        )


def test_duplicate_previous_signal_rejected():
    p, graph = graph_for()
    previous = signals(graph)
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=previous + (previous[0],),
            evidence_summaries=evidence_for(graph),
        )


def test_unknown_evidence_node_rejected():
    p, graph = graph_for()
    bad = CampaignEvidenceSummary(
        "UNKNOWN",
        "a" * 64,
        "b" * 64,
        EvidenceDisposition.INCONCLUSIVE,
        0.5,
        0.5,
        0.5,
        0.5,
        0.5,
        0.5,
    )
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=signals(graph),
            evidence_summaries=(bad,),
        )


def test_duplicate_evidence_rejected():
    p, graph = graph_for()
    evidence = evidence_for(graph)
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=signals(graph),
            evidence_summaries=evidence + evidence,
        )


def test_wrong_policy_type_rejected():
    p, graph = graph_for()
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=p,
            graph=graph,
            previous_signals=signals(graph),
            evidence_summaries=evidence_for(graph),
            policy="bad",
        )


def test_policy_bounds_rejected():
    with pytest.raises(ValidationError):
        FeedbackUpdatePolicy(
            information_gain_retention=1.1,
        )


def test_evidence_bounds_rejected():
    with pytest.raises(ValidationError):
        CampaignEvidenceSummary(
            "NODE",
            "a" * 64,
            "b" * 64,
            EvidenceDisposition.INCONCLUSIVE,
            1.1,
            0.5,
            0.5,
            0.5,
            0.5,
            0.5,
        )


def test_feedback_records_only_for_evidence_nodes():
    p, graph = graph_for()
    _, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph, ordinals=(0, 2)),
    )
    assert {
        item.node_id
        for item in result.records
    } == {
        graph.nodes[0].node_id,
        graph.nodes[2].node_id,
    }


def test_feedback_to_dict():
    p, graph = graph_for()
    _, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    assert (
        result.to_dict()["feedback_sha256"]
        == result.feedback_sha256
    )


def test_feedback_does_not_mutate_program():
    p, graph = graph_for()
    before = p.program_sha256
    EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    assert p.program_sha256 == before


def test_feedback_does_not_mutate_graph():
    p, graph = graph_for()
    before = graph.portfolio_sha256
    EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    assert graph.portfolio_sha256 == before


def test_updated_signals_feed_l4_selector():
    p, graph = graph_for()
    previous = signals(graph)
    updated, feedback = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence_for(graph, ordinals=(0,)),
    )

    selection = AutonomousCampaignSelector().select(
        program=p,
        graph=graph,
        signals=updated,
        policy=CampaignSelectionPolicy(
            max_selected_campaigns=3,
        ),
        completed_node_ids=feedback.completed_node_ids,
    )

    downstream = graph.dependencies[0].downstream_node_id
    record = next(
        item
        for item in selection.records
        if item.node_id == downstream
    )

    assert record.decision.value != "blocked_dependency"


def test_signal_identity_changes_with_evidence():
    p, graph = graph_for()
    previous = signals(graph)
    updated, _ = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=evidence_for(graph),
    )
    assert updated[0].signal_sha256 != previous[0].signal_sha256


def test_feedback_identity_changes_with_policy():
    p, graph = graph_for()
    engine = EvidenceFeedbackEngine()
    _, a = engine.update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    _, b = engine.update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
        policy=FeedbackUpdatePolicy(
            information_gain_retention=0.5,
            uncertainty_retention=0.5,
            novelty_retention=0.5,
            evidence_retention=0.5,
            redundancy_retention=0.5,
        ),
    )
    assert a.feedback_sha256 != b.feedback_sha256


def test_feedback_identity_changes_with_evidence():
    p, graph = graph_for()
    engine = EvidenceFeedbackEngine()
    e1 = evidence_for(graph)
    e2 = tuple(
        replace(item, information_gain=0.7)
        for item in e1
    )
    _, a = engine.update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=e1,
    )
    _, b = engine.update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=e2,
    )
    assert a.feedback_sha256 != b.feedback_sha256


def test_empty_evidence_is_valid_noop():
    p, graph = graph_for()
    previous = signals(graph)
    updated, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=previous,
        evidence_summaries=(),
    )
    assert updated == previous
    assert result.completed_node_ids == ()
    assert result.records == ()


def test_wrong_program_rejected():
    p, graph = graph_for()
    wrong = replace(p, program_id="OTHER")
    with pytest.raises(ValidationError):
        EvidenceFeedbackEngine().update(
            program=wrong,
            graph=graph,
            previous_signals=signals(graph),
            evidence_summaries=evidence_for(graph),
        )


def test_evidence_disposition_preserved():
    _, graph = graph_for()
    item = evidence_for(graph)[0]
    assert item.disposition is EvidenceDisposition.SUPPORTIVE


def test_feedback_record_hashes_valid():
    p, graph = graph_for()
    _, result = EvidenceFeedbackEngine().update(
        program=p,
        graph=graph,
        previous_signals=signals(graph),
        evidence_summaries=evidence_for(graph),
    )
    record = result.records[0]
    assert len(record.previous_signal_sha256) == 64
    assert len(record.evidence_summary_sha256) == 64
    assert len(record.updated_signal_sha256) == 64
