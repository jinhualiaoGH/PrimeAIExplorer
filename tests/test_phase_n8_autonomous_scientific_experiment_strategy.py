from __future__ import annotations

from dataclasses import replace

import pytest

from scientific_theory import (
    ExperimentProposal,
    ExperimentProposalState,
    ExperimentStrategyEngine,
    ExperimentStrategyPolicy,
    validate_experiment_strategy_snapshot,
)


def seeded_strategy():
    engine = ExperimentStrategyEngine()
    strategy = engine.empty()

    strategy = engine.register(
        strategy=strategy,
        experiment_id="EXP-A",
        objective="distinguish A from B",
        theory_ids=("THEORY-A", "THEORY-B"),
    )
    strategy = engine.register(
        strategy=strategy,
        experiment_id="EXP-B",
        objective="distinguish A from C",
        theory_ids=("THEORY-A", "THEORY-C"),
    )
    strategy = engine.register(
        strategy=strategy,
        experiment_id="EXP-C",
        objective="distinguish B from C",
        theory_ids=("THEORY-B", "THEORY-C"),
    )

    strategy = engine.assess(
        strategy=strategy,
        experiment_id="EXP-A",
        expected_information_gain=0.90,
        discrimination_score=0.80,
        estimated_cost=4.0,
    )
    strategy = engine.assess(
        strategy=strategy,
        experiment_id="EXP-B",
        expected_information_gain=0.70,
        discrimination_score=0.70,
        estimated_cost=2.0,
    )
    strategy = engine.assess(
        strategy=strategy,
        experiment_id="EXP-C",
        expected_information_gain=0.80,
        discrimination_score=0.90,
        estimated_cost=3.0,
    )

    return engine, strategy


def test_empty_strategy_is_sealed():
    engine = ExperimentStrategyEngine()
    strategy = engine.empty()

    assert strategy.proposals == ()
    assert len(strategy.strategy_sha256) == 64


def test_registration_is_deterministic():
    engine = ExperimentStrategyEngine()
    strategy = engine.empty()

    strategy = engine.register(
        strategy=strategy,
        experiment_id="EXP-B",
        objective="B",
        theory_ids=("T2", "T1"),
    )
    strategy = engine.register(
        strategy=strategy,
        experiment_id="EXP-A",
        objective="A",
        theory_ids=("T3", "T1"),
    )

    assert [
        proposal.experiment_id
        for proposal in strategy.proposals
    ] == ["EXP-A", "EXP-B"]

    assert strategy.proposal_map()["EXP-B"].theory_ids == (
        "T1",
        "T2",
    )


def test_duplicate_experiment_is_rejected():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP-A",
        objective="A",
        theory_ids=("T1", "T2"),
    )

    with pytest.raises(ValueError):
        engine.register(
            strategy=strategy,
            experiment_id="EXP-A",
            objective="duplicate",
            theory_ids=("T1", "T2"),
        )


def test_discriminative_experiment_requires_two_theories():
    with pytest.raises(ValueError):
        ExperimentProposal(
            experiment_id="EXP",
            objective="single theory",
            theory_ids=("T1",),
        )


def test_duplicate_target_theories_are_rejected():
    with pytest.raises(ValueError):
        ExperimentProposal(
            experiment_id="EXP",
            objective="duplicates",
            theory_ids=("T1", "T1"),
        )


def test_assessment_makes_proposal_eligible():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    strategy = engine.assess(
        strategy=strategy,
        experiment_id="EXP",
        expected_information_gain=0.4,
        discrimination_score=0.5,
        estimated_cost=1.0,
    )

    proposal = strategy.proposal_map()["EXP"]

    assert proposal.state is ExperimentProposalState.ELIGIBLE
    assert proposal.utility_score == pytest.approx(0.9)


def test_cost_weight_affects_utility():
    utility = ExperimentStrategyEngine.calculate_utility(
        expected_information_gain=1.0,
        discrimination_score=1.0,
        estimated_cost=4.0,
        policy=ExperimentStrategyPolicy(
            cost_weight=0.25,
        ),
    )

    assert utility == pytest.approx(1.0)


def test_negative_assessment_values_are_rejected():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    with pytest.raises(ValueError):
        engine.assess(
            strategy=strategy,
            experiment_id="EXP",
            expected_information_gain=-0.1,
            discrimination_score=0.5,
            estimated_cost=1.0,
        )


def test_selection_ranks_by_utility():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=2,
        ),
    )

    assert result.selected_experiment_ids == (
        "EXP-A",
        "EXP-C",
    )
    assert result.deferred_experiment_ids == (
        "EXP-B",
    )


def test_selection_respects_cost_budget():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_total_cost=5.0,
        ),
    )

    assert result.selected_experiment_ids == (
        "EXP-A",
    )
    assert result.metrics.selected_total_cost == pytest.approx(
        4.0
    )


def test_selection_respects_maximum_selected():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=1,
        ),
    )

    assert result.selected_experiment_ids == (
        "EXP-A",
    )


def test_selection_minimum_can_block_infeasible_plan():
    engine, strategy = seeded_strategy()

    with pytest.raises(ValueError):
        engine.select(
            strategy=strategy,
            policy=ExperimentStrategyPolicy(
                minimum_selected=2,
                maximum_total_cost=1.0,
            ),
        )


def test_selection_tie_break_is_deterministic():
    engine = ExperimentStrategyEngine()
    strategy = engine.empty()

    for experiment_id in ("EXP-B", "EXP-A"):
        strategy = engine.register(
            strategy=strategy,
            experiment_id=experiment_id,
            objective="tie",
            theory_ids=("T1", "T2"),
        )
        strategy = engine.assess(
            strategy=strategy,
            experiment_id=experiment_id,
            expected_information_gain=1.0,
            discrimination_score=1.0,
            estimated_cost=1.0,
        )

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=1,
        ),
    )

    assert result.selected_experiment_ids == (
        "EXP-A",
    )


def test_nonselected_eligible_proposals_are_deferred():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=1,
        ),
    )

    assert (
        result.strategy.proposal_map()["EXP-B"].state
        is ExperimentProposalState.DEFERRED
    )


def test_selected_is_planning_state_not_execution_state():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=1,
        ),
    )

    proposal = result.strategy.proposal_map()["EXP-A"]

    assert proposal.state is ExperimentProposalState.SELECTED


def test_unassessed_proposal_cannot_be_manually_selected():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    with pytest.raises(ValueError):
        engine.change_state(
            strategy=strategy,
            experiment_id="EXP",
            to_state=ExperimentProposalState.SELECTED,
            reason="manual",
        )


def test_rejected_proposal_is_terminal():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    strategy = engine.change_state(
        strategy=strategy,
        experiment_id="EXP",
        to_state=ExperimentProposalState.REJECTED,
        reason="not scientifically useful",
    )

    with pytest.raises(ValueError):
        engine.change_state(
            strategy=strategy,
            experiment_id="EXP",
            to_state=ExperimentProposalState.PROPOSED,
            reason="restore",
        )


def test_rejected_proposal_cannot_be_reassessed():
    engine = ExperimentStrategyEngine()
    strategy = engine.register(
        strategy=engine.empty(),
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    strategy = engine.change_state(
        strategy=strategy,
        experiment_id="EXP",
        to_state=ExperimentProposalState.REJECTED,
        reason="reject",
    )

    with pytest.raises(ValueError):
        engine.assess(
            strategy=strategy,
            experiment_id="EXP",
            expected_information_gain=1.0,
            discrimination_score=1.0,
            estimated_cost=1.0,
        )


def test_metrics_report_selection_structure():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=2,
        ),
    )

    metrics = result.metrics

    assert metrics.proposal_count == 3
    assert metrics.selected_count == 2
    assert metrics.deferred_count == 1
    assert metrics.assessed_count == 3
    assert metrics.theory_coverage_count == 3


def test_strategy_hash_changes_on_mutation():
    engine = ExperimentStrategyEngine()
    first = engine.empty()

    second = engine.register(
        strategy=first,
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
    )

    assert first.strategy_sha256 != second.strategy_sha256


def test_event_chain_is_append_only_and_linked():
    engine, strategy = seeded_strategy()

    validate_experiment_strategy_snapshot(strategy)

    for index in range(1, len(strategy.events)):
        assert (
            strategy.events[index].parent_event_sha256
            == strategy.events[index - 1].event_sha256
        )


def test_unknown_experiment_is_rejected():
    engine = ExperimentStrategyEngine()

    with pytest.raises(KeyError):
        engine.assess(
            strategy=engine.empty(),
            experiment_id="missing",
            expected_information_gain=1.0,
            discrimination_score=1.0,
            estimated_cost=1.0,
        )


def test_policy_validation_rejects_invalid_bounds():
    with pytest.raises(ValueError):
        ExperimentStrategyPolicy(
            minimum_selected=3,
            maximum_selected=2,
        )


def test_policy_validation_rejects_negative_weight():
    with pytest.raises(ValueError):
        ExperimentStrategyPolicy(
            cost_weight=-1.0,
        )


def test_validation_rejects_assessed_state_without_scores():
    proposal = ExperimentProposal(
        experiment_id="EXP",
        objective="test",
        theory_ids=("T1", "T2"),
        state=ExperimentProposalState.ELIGIBLE,
    )

    from scientific_theory import ExperimentStrategySnapshot

    strategy = ExperimentStrategySnapshot(
        proposals=(proposal,),
    )

    with pytest.raises(ValueError):
        validate_experiment_strategy_snapshot(strategy)


def test_strategy_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }

    values = {
        state.value
        for state in ExperimentProposalState
    }

    assert forbidden.isdisjoint(values)


def test_strategy_state_vocabulary_does_not_assert_execution():
    forbidden = {
        "running",
        "executed",
        "completed",
        "succeeded",
        "failed_execution",
    }

    values = {
        state.value
        for state in ExperimentProposalState
    }

    assert forbidden.isdisjoint(values)


def test_full_discriminative_strategy_smoke():
    engine, strategy = seeded_strategy()

    result = engine.select(
        strategy=strategy,
        policy=ExperimentStrategyPolicy(
            maximum_selected=2,
            maximum_total_cost=7.0,
        ),
    )

    validate_experiment_strategy_snapshot(
        result.strategy
    )

    assert result.selected_experiment_ids == (
        "EXP-A",
        "EXP-C",
    )
    assert result.metrics.selected_count == 2
    assert result.metrics.theory_coverage_count == 3
