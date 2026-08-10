from __future__ import annotations

from dataclasses import replace

import pytest

from scientific_theory import (
    InstitutionPortfolioAdaptationResult,
    MissionPortfolioState,
    ScientificInstitutionEngine,
    ScientificInstitutionPolicy,
    ScientificInstitutionState,
    ScientificMissionPortfolioEntry,
    validate_scientific_institution_record,
)


def missions():
    return (
        ScientificMissionPortfolioEntry(
            mission_id="MISSION-A",
            objective="Prime information science",
            strategic_value=0.95,
            diversity_value=0.80,
            institutional_alignment=0.95,
            coordination_value=0.85,
            memory_support=0.90,
            estimated_allocation=5.0,
            domains=("number_theory", "ai_science"),
            complementary_mission_ids=("MISSION-C",),
        ),
        ScientificMissionPortfolioEntry(
            mission_id="MISSION-B",
            objective="Broad exploratory science",
            strategic_value=0.55,
            diversity_value=0.90,
            institutional_alignment=0.45,
            coordination_value=0.35,
            memory_support=0.40,
            estimated_allocation=9.0,
            domains=("exploration",),
        ),
        ScientificMissionPortfolioEntry(
            mission_id="MISSION-C",
            objective="Scientific methodology and validation",
            strategic_value=0.90,
            diversity_value=0.95,
            institutional_alignment=0.90,
            coordination_value=0.95,
            memory_support=0.80,
            estimated_allocation=4.0,
            domains=("methodology", "validation"),
            complementary_mission_ids=("MISSION-A",),
        ),
    )


def registered_institution():
    engine = ScientificInstitutionEngine()
    institution = engine.register(
        institution_id="INSTITUTION-1",
        mission_memory_sha256="mission-memory-n13",
        missions=missions(),
    )
    return engine, institution


def active_institution():
    engine, institution = registered_institution()
    return engine, engine.start(institution=institution)


def test_register_creates_planned_institution():
    _, institution = registered_institution()
    assert institution.state is ScientificInstitutionState.PLANNED
    assert len(institution.institution_sha256) == 64


def test_mission_order_is_deterministic():
    engine = ScientificInstitutionEngine()
    institution = engine.register(
        institution_id="I",
        mission_memory_sha256="M",
        missions=(
            missions()[2],
            missions()[0],
            missions()[1],
        ),
    )
    assert [
        mission.mission_id
        for mission in institution.missions
    ] == [
        "MISSION-A",
        "MISSION-B",
        "MISSION-C",
    ]


def test_duplicate_mission_rejected():
    engine = ScientificInstitutionEngine()
    with pytest.raises(ValueError):
        engine.register(
            institution_id="I",
            mission_memory_sha256="M",
            missions=(
                missions()[0],
                missions()[0],
            ),
        )


def test_unknown_complementary_mission_rejected():
    engine = ScientificInstitutionEngine()
    with pytest.raises(ValueError):
        engine.register(
            institution_id="I",
            mission_memory_sha256="M",
            missions=(
                ScientificMissionPortfolioEntry(
                    mission_id="A",
                    objective="x",
                    complementary_mission_ids=("MISSING",),
                ),
            ),
        )


def test_unknown_conflicting_mission_rejected():
    engine = ScientificInstitutionEngine()
    with pytest.raises(ValueError):
        engine.register(
            institution_id="I",
            mission_memory_sha256="M",
            missions=(
                ScientificMissionPortfolioEntry(
                    mission_id="A",
                    objective="x",
                    conflicting_mission_ids=("MISSING",),
                ),
            ),
        )


def test_mission_cannot_complement_itself():
    with pytest.raises(ValueError):
        ScientificMissionPortfolioEntry(
            mission_id="A",
            objective="x",
            complementary_mission_ids=("A",),
        )


def test_mission_cannot_conflict_itself():
    with pytest.raises(ValueError):
        ScientificMissionPortfolioEntry(
            mission_id="A",
            objective="x",
            conflicting_mission_ids=("A",),
        )


def test_complement_conflict_sets_are_disjoint():
    with pytest.raises(ValueError):
        ScientificMissionPortfolioEntry(
            mission_id="A",
            objective="x",
            complementary_mission_ids=("B",),
            conflicting_mission_ids=("B",),
        )


def test_institution_start():
    engine, institution = registered_institution()
    institution = engine.start(institution=institution)
    assert institution.state is ScientificInstitutionState.ACTIVE


def test_nonplanned_institution_cannot_start():
    engine, institution = active_institution()
    with pytest.raises(ValueError):
        engine.start(institution=institution)


def test_pause_and_resume():
    engine, institution = active_institution()
    institution = engine.pause(institution=institution)
    assert institution.state is ScientificInstitutionState.PAUSED
    institution = engine.resume(institution=institution)
    assert institution.state is ScientificInstitutionState.ACTIVE


def test_pause_resume_can_be_disabled():
    engine, institution = active_institution()
    with pytest.raises(ValueError):
        engine.pause(
            institution=institution,
            policy=ScientificInstitutionPolicy(
                allow_pause_resume=False,
            ),
        )


def test_portfolio_score_combines_institution_factors():
    score = ScientificInstitutionEngine.calculate_portfolio_score(
        strategic_value=0.5,
        diversity_value=0.4,
        institutional_alignment=0.3,
        coordination_value=0.2,
        memory_support=0.1,
        estimated_allocation=5.0,
    )
    assert score == pytest.approx(1.5)


def test_cost_weight_affects_portfolio_score():
    score = ScientificInstitutionEngine.calculate_portfolio_score(
        strategic_value=1.0,
        diversity_value=1.0,
        institutional_alignment=1.0,
        coordination_value=1.0,
        memory_support=1.0,
        estimated_allocation=4.0,
        policy=ScientificInstitutionPolicy(
            cost_weight=0.5,
        ),
    )
    assert score == pytest.approx(3.0)


def test_portfolio_adaptation_selects_highest_scores():
    engine, institution = registered_institution()
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=2,
        ),
    )
    assert result.active_mission_ids == (
        "MISSION-A",
        "MISSION-C",
    )
    assert result.deferred_mission_ids == (
        "MISSION-B",
    )


def test_portfolio_adaptation_respects_allocation():
    engine, institution = registered_institution()
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_total_allocation=4.0,
        ),
    )
    assert result.active_mission_ids == (
        "MISSION-C",
    )


def test_portfolio_adaptation_respects_maximum_active():
    engine, institution = registered_institution()
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=1,
        ),
    )
    assert result.active_mission_ids == (
        "MISSION-C",
    )


def test_portfolio_minimum_can_be_infeasible():
    engine, institution = registered_institution()
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            institution=institution,
            policy=ScientificInstitutionPolicy(
                minimum_active_missions=2,
                maximum_total_allocation=2.0,
            ),
        )


def test_tie_break_is_deterministic():
    engine = ScientificInstitutionEngine()
    institution = engine.register(
        institution_id="I",
        mission_memory_sha256="M",
        missions=(
            ScientificMissionPortfolioEntry(
                "B",
                "b",
                strategic_value=1.0,
            ),
            ScientificMissionPortfolioEntry(
                "A",
                "a",
                strategic_value=1.0,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=1,
        ),
    )
    assert result.active_mission_ids == ("A",)


def test_conflicting_missions_are_not_activated_together():
    engine = ScientificInstitutionEngine()
    institution = engine.register(
        institution_id="I",
        mission_memory_sha256="M",
        missions=(
            ScientificMissionPortfolioEntry(
                mission_id="A",
                objective="a",
                strategic_value=1.0,
                conflicting_mission_ids=("B",),
            ),
            ScientificMissionPortfolioEntry(
                mission_id="B",
                objective="b",
                strategic_value=0.9,
                conflicting_mission_ids=("A",),
            ),
            ScientificMissionPortfolioEntry(
                mission_id="C",
                objective="c",
                strategic_value=0.8,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=2,
        ),
    )
    assert result.active_mission_ids == ("A", "C")


def test_retired_mission_is_excluded_from_adaptation():
    engine, institution = registered_institution()
    institution = engine.change_mission_state(
        institution=institution,
        mission_id="MISSION-C",
        to_state=MissionPortfolioState.RETIRED,
        reason="retired",
        policy=ScientificInstitutionPolicy(
            minimum_active_missions=0,
        ),
    )
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=1,
        ),
    )
    assert result.active_mission_ids == (
        "MISSION-A",
    )


def test_retired_mission_is_terminal():
    engine, institution = registered_institution()
    institution = engine.change_mission_state(
        institution=institution,
        mission_id="MISSION-A",
        to_state=MissionPortfolioState.RETIRED,
        reason="retired",
        policy=ScientificInstitutionPolicy(
            minimum_active_missions=0,
        ),
    )
    with pytest.raises(ValueError):
        engine.change_mission_state(
            institution=institution,
            mission_id="MISSION-A",
            to_state=MissionPortfolioState.ACTIVE,
            reason="restore",
            policy=ScientificInstitutionPolicy(
                minimum_active_missions=0,
            ),
        )


def test_active_institution_mission_floor_is_protected():
    engine, institution = active_institution()
    institution = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=1,
        ),
    ).institution

    active_mission_id = next(
        mission.mission_id
        for mission in institution.missions
        if mission.state is MissionPortfolioState.ACTIVE
    )

    with pytest.raises(ValueError):
        engine.change_mission_state(
            institution=institution,
            mission_id=active_mission_id,
            to_state=MissionPortfolioState.DEFERRED,
            reason="remove final active mission",
        )


def test_unknown_mission_rejected():
    engine, institution = registered_institution()
    with pytest.raises(KeyError):
        engine.change_mission_state(
            institution=institution,
            mission_id="MISSING",
            to_state=MissionPortfolioState.ACTIVE,
            reason="x",
        )


def test_metrics_report_institution_structure():
    engine, institution = registered_institution()
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=2,
        ),
    )
    metrics = result.metrics
    assert metrics.mission_count == 3
    assert metrics.active_count == 2
    assert metrics.deferred_count == 1
    assert metrics.active_total_allocation == pytest.approx(
        9.0
    )
    assert metrics.active_domain_count == 4


def test_institution_hash_changes_on_mutation():
    engine, institution = registered_institution()
    first = institution.institution_sha256
    institution = engine.start(institution=institution)
    assert institution.institution_sha256 != first


def test_event_chain_is_linked():
    engine, institution = active_institution()
    validate_scientific_institution_record(
        institution
    )
    for index in range(1, len(institution.events)):
        assert (
            institution.events[index].parent_event_sha256
            == institution.events[index - 1].event_sha256
        )


def test_institution_can_complete():
    engine, institution = active_institution()
    institution = engine.complete(
        institution=institution
    )
    assert institution.state is ScientificInstitutionState.COMPLETED


def test_institution_can_stop():
    engine, institution = active_institution()
    institution = engine.stop(
        institution=institution,
        reason="strategic stop",
    )
    assert institution.state is ScientificInstitutionState.STOPPED


def test_institution_can_cancel_before_completion():
    engine, institution = registered_institution()
    institution = engine.cancel(
        institution=institution,
        reason="withdrawn",
    )
    assert institution.state is ScientificInstitutionState.CANCELLED


def test_completed_institution_cannot_be_cancelled():
    engine, institution = active_institution()
    institution = engine.complete(
        institution=institution
    )
    with pytest.raises(ValueError):
        engine.cancel(
            institution=institution,
            reason="too late",
        )


def test_policy_rejects_invalid_mission_bounds():
    with pytest.raises(ValueError):
        ScientificInstitutionPolicy(
            minimum_active_missions=3,
            maximum_active_missions=2,
        )


def test_policy_rejects_negative_weight():
    with pytest.raises(ValueError):
        ScientificInstitutionPolicy(
            cost_weight=-1.0,
        )


def test_mission_portfolio_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in MissionPortfolioState
    }
    assert forbidden.isdisjoint(values)


def test_institution_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in ScientificInstitutionState
    }
    assert forbidden.isdisjoint(values)


def test_adaptation_can_run_while_institution_paused():
    engine, institution = active_institution()
    institution = engine.pause(
        institution=institution
    )
    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=2,
        ),
    )
    assert result.active_mission_ids == (
        "MISSION-A",
        "MISSION-C",
    )


def test_adaptation_rejected_after_completion():
    engine, institution = active_institution()
    institution = engine.complete(
        institution=institution
    )
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            institution=institution
        )


def test_multi_mission_institution_planning_smoke():
    engine, institution = active_institution()

    result = engine.adapt_portfolio(
        institution=institution,
        policy=ScientificInstitutionPolicy(
            maximum_active_missions=2,
            maximum_total_allocation=9.0,
            cost_weight=0.05,
        ),
        reason="adapt institution mission portfolio from N13 evidence",
    )

    validate_scientific_institution_record(
        result.institution
    )

    assert isinstance(
        result,
        InstitutionPortfolioAdaptationResult,
    )
    assert result.active_mission_ids == (
        "MISSION-A",
        "MISSION-C",
    )
    assert result.deferred_mission_ids == (
        "MISSION-B",
    )
    assert result.metrics.active_count == 2
    assert (
        result.metrics.active_total_allocation
        == pytest.approx(9.0)
    )
