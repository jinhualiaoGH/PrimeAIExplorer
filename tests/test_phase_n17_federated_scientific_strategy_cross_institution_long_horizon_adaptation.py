from __future__ import annotations

import pytest

from scientific_theory import (
    FederatedAdaptationKind,
    FederatedObjectiveAdaptationResult,
    FederatedObjectiveState,
    FederatedStrategicObjective,
    FederatedStrategyEngine,
    FederatedStrategyPolicy,
    FederatedStrategyState,
    validate_federated_strategy_record,
)


def objectives():
    return (
        FederatedStrategicObjective(
            objective_id="OBJECTIVE-A",
            description="Coordinate prime information science",
            evidence_support=0.95,
            federation_alignment=0.95,
            cross_institution_diversity=0.80,
            resilience_value=0.90,
            coordination_value=0.90,
            estimated_allocation=5.0,
            supporting_institution_ids=(
                "INSTITUTION-A",
                "INSTITUTION-C",
            ),
            preferred_domains=(
                "number_theory",
                "ai_science",
            ),
        ),
        FederatedStrategicObjective(
            objective_id="OBJECTIVE-B",
            description="Broad federation exploration",
            evidence_support=0.45,
            federation_alignment=0.55,
            cross_institution_diversity=0.95,
            resilience_value=0.50,
            coordination_value=0.40,
            estimated_allocation=9.0,
            supporting_institution_ids=(
                "INSTITUTION-B",
            ),
            preferred_domains=(
                "exploration",
            ),
        ),
        FederatedStrategicObjective(
            objective_id="OBJECTIVE-C",
            description="Federated methodology and validation",
            evidence_support=0.90,
            federation_alignment=0.90,
            cross_institution_diversity=0.90,
            resilience_value=0.95,
            coordination_value=0.95,
            estimated_allocation=4.0,
            supporting_institution_ids=(
                "INSTITUTION-A",
                "INSTITUTION-C",
            ),
            preferred_domains=(
                "methodology",
                "validation",
            ),
        ),
    )


def registered():
    engine = FederatedStrategyEngine()
    strategy = engine.register(
        strategy_id="FED-STRATEGY-1",
        federation_sha256="federation-n16",
        objectives=objectives(),
    )
    return engine, strategy


def active():
    engine, strategy = registered()
    return engine, engine.activate(strategy=strategy)


def test_01_register_draft_and_sealed():
    _, strategy = registered()
    assert strategy.state is FederatedStrategyState.DRAFT
    assert len(strategy.strategy_sha256) == 64


def test_02_order_deterministic():
    engine = FederatedStrategyEngine()
    strategy = engine.register(
        strategy_id="S",
        federation_sha256="F",
        objectives=(
            objectives()[2],
            objectives()[0],
            objectives()[1],
        ),
    )
    assert [
        objective.objective_id
        for objective in strategy.objectives
    ] == [
        "OBJECTIVE-A",
        "OBJECTIVE-B",
        "OBJECTIVE-C",
    ]


def test_03_duplicate_objective_rejected():
    engine = FederatedStrategyEngine()
    with pytest.raises(ValueError):
        engine.register(
            strategy_id="S",
            federation_sha256="F",
            objectives=(
                objectives()[0],
                objectives()[0],
            ),
        )


def test_04_domain_overlap_rejected():
    with pytest.raises(ValueError):
        FederatedStrategicObjective(
            objective_id="O",
            description="x",
            preferred_domains=("a",),
            avoid_domains=("a",),
        )


def test_05_activate():
    engine, strategy = registered()
    assert engine.activate(
        strategy=strategy
    ).state is FederatedStrategyState.ACTIVE


def test_06_non_draft_cannot_activate():
    engine, strategy = active()
    with pytest.raises(ValueError):
        engine.activate(strategy=strategy)


def test_07_pause_resume():
    engine, strategy = active()
    strategy = engine.pause(strategy=strategy)
    assert strategy.state is FederatedStrategyState.PAUSED
    strategy = engine.resume(strategy=strategy)
    assert strategy.state is FederatedStrategyState.ACTIVE


def test_08_pause_policy():
    engine, strategy = active()
    with pytest.raises(ValueError):
        engine.pause(
            strategy=strategy,
            policy=FederatedStrategyPolicy(
                allow_pause_resume=False,
            ),
        )


def test_09_score_combines_factors():
    score = FederatedStrategyEngine.calculate_objective_score(
        evidence_support=0.5,
        federation_alignment=0.4,
        cross_institution_diversity=0.3,
        resilience_value=0.2,
        coordination_value=0.1,
        estimated_allocation=5.0,
    )
    assert score == pytest.approx(1.5)


def test_10_cost_weight_affects_score():
    score = FederatedStrategyEngine.calculate_objective_score(
        evidence_support=1.0,
        federation_alignment=1.0,
        cross_institution_diversity=1.0,
        resilience_value=1.0,
        coordination_value=1.0,
        estimated_allocation=4.0,
        policy=FederatedStrategyPolicy(
            cost_weight=0.5,
        ),
    )
    assert score == pytest.approx(3.0)


def test_11_adapt_top_two():
    engine, strategy = registered()
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=2,
        ),
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-A",
        "OBJECTIVE-C",
    )
    assert result.deferred_objective_ids == (
        "OBJECTIVE-B",
    )


def test_12_allocation_limit():
    engine, strategy = registered()
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_total_allocation=4.0,
        ),
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-C",
    )


def test_13_maximum_active():
    engine, strategy = registered()
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=1,
        ),
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-C",
    )


def test_14_infeasible_floor():
    engine, strategy = registered()
    with pytest.raises(ValueError):
        engine.adapt_objectives(
            strategy=strategy,
            policy=FederatedStrategyPolicy(
                minimum_active_objectives=2,
                maximum_total_allocation=2.0,
            ),
        )


def test_15_tie_break():
    engine = FederatedStrategyEngine()
    strategy = engine.register(
        strategy_id="S",
        federation_sha256="F",
        objectives=(
            FederatedStrategicObjective(
                "B",
                "b",
                evidence_support=1.0,
            ),
            FederatedStrategicObjective(
                "A",
                "a",
                evidence_support=1.0,
            ),
        ),
    )
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=1,
        ),
    )
    assert result.active_objective_ids == ("A",)


def test_16_completed_excluded():
    engine, strategy = registered()
    strategy = engine.change_objective_state(
        strategy=strategy,
        objective_id="OBJECTIVE-C",
        to_state=FederatedObjectiveState.COMPLETED,
        reason="done",
        policy=FederatedStrategyPolicy(
            minimum_active_objectives=0,
        ),
    )
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=1,
        ),
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-A",
    )


def test_17_retired_terminal():
    engine, strategy = registered()
    strategy = engine.change_objective_state(
        strategy=strategy,
        objective_id="OBJECTIVE-A",
        to_state=FederatedObjectiveState.RETIRED,
        reason="retire",
        policy=FederatedStrategyPolicy(
            minimum_active_objectives=0,
        ),
    )
    with pytest.raises(ValueError):
        engine.change_objective_state(
            strategy=strategy,
            objective_id="OBJECTIVE-A",
            to_state=FederatedObjectiveState.ACTIVE,
            reason="restore",
            policy=FederatedStrategyPolicy(
                minimum_active_objectives=0,
            ),
        )


def test_18_completed_terminal():
    engine, strategy = registered()
    strategy = engine.change_objective_state(
        strategy=strategy,
        objective_id="OBJECTIVE-A",
        to_state=FederatedObjectiveState.COMPLETED,
        reason="done",
        policy=FederatedStrategyPolicy(
            minimum_active_objectives=0,
        ),
    )
    with pytest.raises(ValueError):
        engine.change_objective_state(
            strategy=strategy,
            objective_id="OBJECTIVE-A",
            to_state=FederatedObjectiveState.ACTIVE,
            reason="restore",
            policy=FederatedStrategyPolicy(
                minimum_active_objectives=0,
            ),
        )


def test_19_active_floor_protected():
    engine, strategy = active()
    strategy = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=1,
        ),
    ).strategy

    objective_id = next(
        objective.objective_id
        for objective in strategy.objectives
        if objective.state is FederatedObjectiveState.ACTIVE
    )

    with pytest.raises(ValueError):
        engine.change_objective_state(
            strategy=strategy,
            objective_id=objective_id,
            to_state=FederatedObjectiveState.DEFERRED,
            reason="remove final active objective",
        )


def test_20_unknown_objective():
    engine, strategy = registered()
    with pytest.raises(KeyError):
        engine.change_objective_state(
            strategy=strategy,
            objective_id="MISSING",
            to_state=FederatedObjectiveState.ACTIVE,
            reason="x",
        )


def test_21_change_requires_two_institutions():
    engine, strategy = active()
    with pytest.raises(ValueError):
        engine.propose_adaptation(
            strategy=strategy,
            proposal_id="P1",
            kind=FederatedAdaptationKind.REBALANCE,
            rationale="change",
            supporting_institution_ids=(
                "INSTITUTION-A",
            ),
        )


def test_22_continue_one_institution():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.CONTINUE,
        rationale="continue",
        supporting_institution_ids=(
            "INSTITUTION-A",
        ),
    )
    assert (
        strategy.proposal_map()["P1"].kind
        is FederatedAdaptationKind.CONTINUE
    )


def test_23_multi_institution_change():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.REBALANCE,
        rationale="rebalance",
        supporting_institution_ids=(
            "INSTITUTION-C",
            "INSTITUTION-A",
        ),
        target_objective_ids=(
            "OBJECTIVE-C",
            "OBJECTIVE-A",
        ),
    )
    proposal = strategy.proposal_map()["P1"]
    assert proposal.supporting_institution_ids == (
        "INSTITUTION-A",
        "INSTITUTION-C",
    )
    assert len(proposal.proposal_sha256) == 64
    assert strategy.state is FederatedStrategyState.ADAPTING


def test_24_duplicate_proposal():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.CONTINUE,
        rationale="continue",
        supporting_institution_ids=("INSTITUTION-A",),
    )
    with pytest.raises(ValueError):
        engine.propose_adaptation(
            strategy=strategy,
            proposal_id="P1",
            kind=FederatedAdaptationKind.CONTINUE,
            rationale="duplicate",
            supporting_institution_ids=("INSTITUTION-A",),
        )


def test_25_unknown_target():
    engine, strategy = active()
    with pytest.raises(ValueError):
        engine.propose_adaptation(
            strategy=strategy,
            proposal_id="P1",
            kind=FederatedAdaptationKind.REBALANCE,
            rationale="bad target",
            supporting_institution_ids=(
                "INSTITUTION-A",
                "INSTITUTION-C",
            ),
            target_objective_ids=("MISSING",),
        )


def test_26_apply_continue():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.CONTINUE,
        rationale="continue",
        supporting_institution_ids=("INSTITUTION-A",),
    )
    assert engine.apply_adaptation(
        strategy=strategy,
        proposal_id="P1",
    ).state is FederatedStrategyState.ACTIVE


def test_27_apply_pause():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.PAUSE,
        rationale="pause",
        supporting_institution_ids=(
            "INSTITUTION-A",
            "INSTITUTION-C",
        ),
    )
    assert engine.apply_adaptation(
        strategy=strategy,
        proposal_id="P1",
    ).state is FederatedStrategyState.PAUSED


def test_28_apply_retire():
    engine, strategy = active()
    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="P1",
        kind=FederatedAdaptationKind.RETIRE,
        rationale="retire",
        supporting_institution_ids=(
            "INSTITUTION-A",
            "INSTITUTION-C",
        ),
    )
    assert engine.apply_adaptation(
        strategy=strategy,
        proposal_id="P1",
    ).state is FederatedStrategyState.RETIRED


def test_29_unknown_proposal():
    engine, strategy = active()
    with pytest.raises(KeyError):
        engine.apply_adaptation(
            strategy=strategy,
            proposal_id="MISSING",
        )


def test_30_metrics():
    engine, strategy = registered()
    metrics = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=2,
        ),
    ).metrics
    assert metrics.objective_count == 3
    assert metrics.active_count == 2
    assert metrics.deferred_count == 1
    assert metrics.active_total_allocation == pytest.approx(9.0)
    assert metrics.active_domain_count == 4


def test_31_hash_changes():
    engine, strategy = registered()
    assert engine.activate(
        strategy=strategy
    ).strategy_sha256 != strategy.strategy_sha256


def test_32_event_chain():
    engine, strategy = active()
    validate_federated_strategy_record(strategy)
    assert all(
        strategy.events[index].parent_event_sha256
        == strategy.events[index - 1].event_sha256
        for index in range(1, len(strategy.events))
    )


def test_33_supersede():
    engine, strategy = active()
    assert engine.supersede(
        strategy=strategy,
        reason="new strategy",
    ).state is FederatedStrategyState.SUPERSEDED


def test_34_retire():
    engine, strategy = active()
    assert engine.retire(
        strategy=strategy,
        reason="retire",
    ).state is FederatedStrategyState.RETIRED


def test_35_invalid_policy_bounds():
    with pytest.raises(ValueError):
        FederatedStrategyPolicy(
            minimum_active_objectives=3,
            maximum_active_objectives=2,
        )


def test_36_negative_weight():
    with pytest.raises(ValueError):
        FederatedStrategyPolicy(
            cost_weight=-1.0,
        )


def test_37_zero_change_support():
    with pytest.raises(ValueError):
        FederatedStrategyPolicy(
            minimum_supporting_institutions_for_change=0,
        )


def test_38_truth_boundary():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        item.value
        for item in FederatedStrategyState
    } | {
        item.value
        for item in FederatedObjectiveState
    }
    assert forbidden.isdisjoint(values)


def test_39_paused_adaptation():
    engine, strategy = active()
    strategy = engine.pause(strategy=strategy)
    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=2,
        ),
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-A",
        "OBJECTIVE-C",
    )


def test_40_federated_strategy_smoke():
    engine, strategy = active()

    result = engine.adapt_objectives(
        strategy=strategy,
        policy=FederatedStrategyPolicy(
            maximum_active_objectives=2,
            maximum_total_allocation=9.0,
            cost_weight=0.05,
        ),
    )

    strategy = result.strategy

    strategy = engine.propose_adaptation(
        strategy=strategy,
        proposal_id="PROPOSAL-1",
        kind=FederatedAdaptationKind.REBALANCE,
        rationale=(
            "repeated cross-institution support "
            "justifies federation rebalancing"
        ),
        supporting_institution_ids=(
            "INSTITUTION-A",
            "INSTITUTION-C",
        ),
        target_objective_ids=(
            "OBJECTIVE-A",
            "OBJECTIVE-C",
        ),
    )

    strategy = engine.apply_adaptation(
        strategy=strategy,
        proposal_id="PROPOSAL-1",
    )

    validate_federated_strategy_record(
        strategy
    )

    assert isinstance(
        result,
        FederatedObjectiveAdaptationResult,
    )
    assert result.active_objective_ids == (
        "OBJECTIVE-A",
        "OBJECTIVE-C",
    )
    assert result.deferred_objective_ids == (
        "OBJECTIVE-B",
    )
    assert strategy.state is FederatedStrategyState.ACTIVE
