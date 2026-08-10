from __future__ import annotations

import pytest

from scientific_theory import (
    FederatedInstitution,
    FederationAdaptationResult,
    FederationPolicy,
    FederationState,
    InstitutionMembershipState,
    ScientificFederationEngine,
    validate_scientific_federation_record,
)


def institutions():
    return (
        FederatedInstitution(
            institution_id="INSTITUTION-A",
            objective="Prime information science",
            strategy_sha256="strategy-a",
            strategic_alignment=0.95,
            diversity_value=0.75,
            evidence_maturity=0.90,
            coordination_value=0.85,
            resilience_value=0.90,
            estimated_allocation=5.0,
            domains=("number_theory", "ai_science"),
            complementary_institution_ids=("INSTITUTION-C",),
        ),
        FederatedInstitution(
            institution_id="INSTITUTION-B",
            objective="Broad exploratory science",
            strategy_sha256="strategy-b",
            strategic_alignment=0.55,
            diversity_value=0.90,
            evidence_maturity=0.45,
            coordination_value=0.40,
            resilience_value=0.50,
            estimated_allocation=9.0,
            domains=("exploration",),
        ),
        FederatedInstitution(
            institution_id="INSTITUTION-C",
            objective="Scientific methodology and validation",
            strategy_sha256="strategy-c",
            strategic_alignment=0.90,
            diversity_value=0.95,
            evidence_maturity=0.85,
            coordination_value=0.95,
            resilience_value=0.95,
            estimated_allocation=4.0,
            domains=("methodology", "validation"),
            complementary_institution_ids=("INSTITUTION-A",),
        ),
    )


def registered():
    engine = ScientificFederationEngine()
    federation = engine.register(
        federation_id="FEDERATION-1",
        institution_memory_sha256="institution-memory-n15",
        institutions=institutions(),
    )
    return engine, federation


def active():
    engine, federation = registered()
    return engine, engine.start(federation=federation)


def test_01_register_planned_and_sealed():
    _, federation = registered()
    assert federation.state is FederationState.PLANNED
    assert len(federation.federation_sha256) == 64


def test_02_order_deterministic():
    engine = ScientificFederationEngine()
    federation = engine.register(
        federation_id="F",
        institution_memory_sha256="M",
        institutions=(
            institutions()[2],
            institutions()[0],
            institutions()[1],
        ),
    )
    assert [
        item.institution_id
        for item in federation.institutions
    ] == [
        "INSTITUTION-A",
        "INSTITUTION-B",
        "INSTITUTION-C",
    ]


def test_03_duplicate_institution_rejected():
    engine = ScientificFederationEngine()
    with pytest.raises(ValueError):
        engine.register(
            federation_id="F",
            institution_memory_sha256="M",
            institutions=(
                institutions()[0],
                institutions()[0],
            ),
        )


def test_04_unknown_complement_rejected():
    engine = ScientificFederationEngine()
    with pytest.raises(ValueError):
        engine.register(
            federation_id="F",
            institution_memory_sha256="M",
            institutions=(
                FederatedInstitution(
                    institution_id="A",
                    objective="a",
                    strategy_sha256="s",
                    complementary_institution_ids=("MISSING",),
                ),
            ),
        )


def test_05_unknown_conflict_rejected():
    engine = ScientificFederationEngine()
    with pytest.raises(ValueError):
        engine.register(
            federation_id="F",
            institution_memory_sha256="M",
            institutions=(
                FederatedInstitution(
                    institution_id="A",
                    objective="a",
                    strategy_sha256="s",
                    conflicting_institution_ids=("MISSING",),
                ),
            ),
        )


def test_06_self_complement_rejected():
    with pytest.raises(ValueError):
        FederatedInstitution(
            institution_id="A",
            objective="a",
            strategy_sha256="s",
            complementary_institution_ids=("A",),
        )


def test_07_self_conflict_rejected():
    with pytest.raises(ValueError):
        FederatedInstitution(
            institution_id="A",
            objective="a",
            strategy_sha256="s",
            conflicting_institution_ids=("A",),
        )


def test_08_complement_conflict_overlap_rejected():
    with pytest.raises(ValueError):
        FederatedInstitution(
            institution_id="A",
            objective="a",
            strategy_sha256="s",
            complementary_institution_ids=("B",),
            conflicting_institution_ids=("B",),
        )


def test_09_start():
    engine, federation = registered()
    assert engine.start(
        federation=federation
    ).state is FederationState.ACTIVE


def test_10_nonplanned_cannot_start():
    engine, federation = active()
    with pytest.raises(ValueError):
        engine.start(federation=federation)


def test_11_pause_resume():
    engine, federation = active()
    federation = engine.pause(federation=federation)
    assert federation.state is FederationState.PAUSED
    federation = engine.resume(federation=federation)
    assert federation.state is FederationState.ACTIVE


def test_12_pause_disabled():
    engine, federation = active()
    with pytest.raises(ValueError):
        engine.pause(
            federation=federation,
            policy=FederationPolicy(
                allow_pause_resume=False,
            ),
        )


def test_13_score_combines_factors():
    score = ScientificFederationEngine.calculate_federation_score(
        strategic_alignment=0.5,
        diversity_value=0.4,
        evidence_maturity=0.3,
        coordination_value=0.2,
        resilience_value=0.1,
        estimated_allocation=5.0,
    )
    assert score == pytest.approx(1.5)


def test_14_cost_weight_affects_score():
    score = ScientificFederationEngine.calculate_federation_score(
        strategic_alignment=1.0,
        diversity_value=1.0,
        evidence_maturity=1.0,
        coordination_value=1.0,
        resilience_value=1.0,
        estimated_allocation=4.0,
        policy=FederationPolicy(
            cost_weight=0.5,
        ),
    )
    assert score == pytest.approx(3.0)


def test_15_adaptation_selects_top_two():
    engine, federation = registered()
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
        ),
    )
    assert result.active_institution_ids == (
        "INSTITUTION-A",
        "INSTITUTION-C",
    )
    assert result.deferred_institution_ids == (
        "INSTITUTION-B",
    )


def test_16_allocation_limit():
    engine, federation = registered()
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_total_allocation=4.0,
        ),
    )
    assert result.active_institution_ids == (
        "INSTITUTION-C",
    )


def test_17_maximum_active():
    engine, federation = registered()
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=1,
        ),
    )
    assert result.active_institution_ids == (
        "INSTITUTION-C",
    )


def test_18_infeasible_floor():
    engine, federation = registered()
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            federation=federation,
            policy=FederationPolicy(
                minimum_active_institutions=2,
                maximum_total_allocation=2.0,
            ),
        )


def test_19_tie_break_deterministic():
    engine = ScientificFederationEngine()
    federation = engine.register(
        federation_id="F",
        institution_memory_sha256="M",
        institutions=(
            FederatedInstitution(
                "B",
                "b",
                "sb",
                strategic_alignment=1.0,
            ),
            FederatedInstitution(
                "A",
                "a",
                "sa",
                strategic_alignment=1.0,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=1,
        ),
    )
    assert result.active_institution_ids == ("A",)


def test_20_conflicting_institutions_not_active_together():
    engine = ScientificFederationEngine()
    federation = engine.register(
        federation_id="F",
        institution_memory_sha256="M",
        institutions=(
            FederatedInstitution(
                "A",
                "a",
                "sa",
                strategic_alignment=1.0,
                conflicting_institution_ids=("B",),
            ),
            FederatedInstitution(
                "B",
                "b",
                "sb",
                strategic_alignment=0.9,
                conflicting_institution_ids=("A",),
            ),
            FederatedInstitution(
                "C",
                "c",
                "sc",
                strategic_alignment=0.8,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
        ),
    )
    assert result.active_institution_ids == ("A", "C")


def test_21_retired_excluded():
    engine, federation = registered()
    federation = engine.change_membership_state(
        federation=federation,
        institution_id="INSTITUTION-C",
        to_state=InstitutionMembershipState.RETIRED,
        reason="retire",
        policy=FederationPolicy(
            minimum_active_institutions=0,
        ),
    )
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=1,
        ),
    )
    assert result.active_institution_ids == (
        "INSTITUTION-A",
    )


def test_22_retired_terminal():
    engine, federation = registered()
    federation = engine.change_membership_state(
        federation=federation,
        institution_id="INSTITUTION-A",
        to_state=InstitutionMembershipState.RETIRED,
        reason="retire",
        policy=FederationPolicy(
            minimum_active_institutions=0,
        ),
    )
    with pytest.raises(ValueError):
        engine.change_membership_state(
            federation=federation,
            institution_id="INSTITUTION-A",
            to_state=InstitutionMembershipState.ACTIVE,
            reason="restore",
            policy=FederationPolicy(
                minimum_active_institutions=0,
            ),
        )


def test_23_active_floor_protected():
    engine, federation = active()
    federation = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=1,
        ),
    ).federation

    institution_id = next(
        item.institution_id
        for item in federation.institutions
        if item.state is InstitutionMembershipState.ACTIVE
    )

    with pytest.raises(ValueError):
        engine.change_membership_state(
            federation=federation,
            institution_id=institution_id,
            to_state=InstitutionMembershipState.DEFERRED,
            reason="remove final active institution",
        )


def test_24_unknown_institution():
    engine, federation = registered()
    with pytest.raises(KeyError):
        engine.change_membership_state(
            federation=federation,
            institution_id="MISSING",
            to_state=InstitutionMembershipState.ACTIVE,
            reason="x",
        )


def test_25_metrics():
    engine, federation = registered()
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
        ),
    )
    metrics = result.metrics
    assert metrics.institution_count == 3
    assert metrics.active_count == 2
    assert metrics.deferred_count == 1
    assert metrics.active_total_allocation == pytest.approx(9.0)
    assert metrics.active_domain_count == 4


def test_26_hash_changes():
    engine, federation = registered()
    first = federation.federation_sha256
    federation = engine.start(federation=federation)
    assert federation.federation_sha256 != first


def test_27_event_chain():
    engine, federation = active()
    validate_scientific_federation_record(
        federation
    )
    assert all(
        federation.events[index].parent_event_sha256
        == federation.events[index - 1].event_sha256
        for index in range(1, len(federation.events))
    )


def test_28_complete():
    engine, federation = active()
    federation = engine.complete(
        federation=federation
    )
    assert federation.state is FederationState.COMPLETED


def test_29_stop():
    engine, federation = active()
    federation = engine.stop(
        federation=federation,
        reason="strategic stop",
    )
    assert federation.state is FederationState.STOPPED


def test_30_cancel():
    engine, federation = registered()
    federation = engine.cancel(
        federation=federation,
        reason="withdrawn",
    )
    assert federation.state is FederationState.CANCELLED


def test_31_completed_cannot_cancel():
    engine, federation = active()
    federation = engine.complete(
        federation=federation
    )
    with pytest.raises(ValueError):
        engine.cancel(
            federation=federation,
            reason="too late",
        )


def test_32_invalid_policy_bounds():
    with pytest.raises(ValueError):
        FederationPolicy(
            minimum_active_institutions=3,
            maximum_active_institutions=2,
        )


def test_33_negative_weight():
    with pytest.raises(ValueError):
        FederationPolicy(
            cost_weight=-1.0,
        )


def test_34_membership_vocabulary_no_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in InstitutionMembershipState
    }
    assert forbidden.isdisjoint(values)


def test_35_federation_vocabulary_no_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in FederationState
    }
    assert forbidden.isdisjoint(values)


def test_36_high_score_not_truth_state():
    item = FederatedInstitution(
        institution_id="A",
        objective="a",
        strategy_sha256="s",
        strategic_alignment=1.0,
        evidence_maturity=1.0,
    )
    assert item.state is InstitutionMembershipState.PROPOSED


def test_37_adaptation_while_paused():
    engine, federation = active()
    federation = engine.pause(
        federation=federation
    )
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
        ),
    )
    assert result.active_institution_ids == (
        "INSTITUTION-A",
        "INSTITUTION-C",
    )


def test_38_adaptation_after_completion_rejected():
    engine, federation = active()
    federation = engine.complete(
        federation=federation
    )
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            federation=federation
        )


def test_39_result_type():
    engine, federation = registered()
    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
        ),
    )
    assert isinstance(
        result,
        FederationAdaptationResult,
    )


def test_40_federation_smoke():
    engine, federation = active()

    result = engine.adapt_portfolio(
        federation=federation,
        policy=FederationPolicy(
            maximum_active_institutions=2,
            maximum_total_allocation=9.0,
            cost_weight=0.05,
        ),
        reason=(
            "coordinate scientific institutions "
            "from N15 strategy evidence"
        ),
    )

    validate_scientific_federation_record(
        result.federation
    )

    assert result.active_institution_ids == (
        "INSTITUTION-A",
        "INSTITUTION-C",
    )
    assert result.deferred_institution_ids == (
        "INSTITUTION-B",
    )
    assert result.metrics.active_count == 2
    assert (
        result.metrics.active_total_allocation
        == pytest.approx(9.0)
    )
