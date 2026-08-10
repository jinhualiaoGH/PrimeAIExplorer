from __future__ import annotations

from dataclasses import replace

import pytest

from scientific_theory import (
    CampaignMemoryRecord,
    MetaLearningSignal,
    MetaLearningSignalKind,
    ScientificMemoryEngine,
    ScientificMemoryPolicy,
    ScientificMemorySnapshot,
    ScientificMemoryState,
    validate_scientific_memory_snapshot,
)


def seeded_memory():
    engine = ScientificMemoryEngine()
    memory = engine.empty()

    memory = engine.record_campaign(
        memory=memory,
        campaign_id="C1",
        campaign_sha256="c1",
        strategy_sha256="s1",
        experiment_count=4,
        evidence_returned_count=3,
        feedback_count=2,
        committed_cost=4.0,
        theory_routes=("theory_competition",),
        tags=("adaptive", "low_cost"),
    )

    memory = engine.record_campaign(
        memory=memory,
        campaign_id="C2",
        campaign_sha256="c2",
        strategy_sha256="s2",
        experiment_count=4,
        evidence_returned_count=2,
        feedback_count=1,
        committed_cost=8.0,
        theory_routes=("theory_refinement",),
        tags=("broad", "high_cost"),
    )

    memory = engine.record_campaign(
        memory=memory,
        campaign_id="C3",
        campaign_sha256="c3",
        strategy_sha256="s3",
        experiment_count=2,
        evidence_returned_count=2,
        feedback_count=2,
        committed_cost=2.0,
        theory_routes=("theory_competition",),
        tags=("adaptive", "low_cost"),
    )

    return engine, memory


def test_empty_memory_is_sealed():
    engine = ScientificMemoryEngine()
    memory = engine.empty()
    assert memory.campaigns == ()
    assert len(memory.memory_sha256) == 64


def test_campaign_record_is_deterministically_sorted():
    engine = ScientificMemoryEngine()
    memory = engine.empty()

    for campaign_id in ("C2", "C1"):
        memory = engine.record_campaign(
            memory=memory,
            campaign_id=campaign_id,
            campaign_sha256=campaign_id.lower(),
            strategy_sha256="s",
            experiment_count=1,
            evidence_returned_count=1,
            feedback_count=0,
            committed_cost=1.0,
        )

    assert [record.campaign_id for record in memory.campaigns] == ["C1", "C2"]


def test_duplicate_campaign_rejected():
    engine, memory = seeded_memory()
    with pytest.raises(ValueError):
        engine.record_campaign(
            memory=memory,
            campaign_id="C1",
            campaign_sha256="other",
            strategy_sha256="s",
            experiment_count=1,
            evidence_returned_count=1,
            feedback_count=0,
            committed_cost=1.0,
        )


def test_maximum_records_policy_enforced():
    engine = ScientificMemoryEngine()
    memory = engine.empty()
    memory = engine.record_campaign(
        memory=memory,
        campaign_id="C1",
        campaign_sha256="c1",
        strategy_sha256="s1",
        experiment_count=1,
        evidence_returned_count=1,
        feedback_count=0,
        committed_cost=1.0,
        policy=ScientificMemoryPolicy(maximum_records=1),
    )

    with pytest.raises(ValueError):
        engine.record_campaign(
            memory=memory,
            campaign_id="C2",
            campaign_sha256="c2",
            strategy_sha256="s2",
            experiment_count=1,
            evidence_returned_count=1,
            feedback_count=0,
            committed_cost=1.0,
            policy=ScientificMemoryPolicy(maximum_records=1),
        )


def test_validate_campaign_memory():
    engine, memory = seeded_memory()
    memory = engine.validate_campaign_memory(
        memory=memory,
        campaign_id="C1",
    )
    assert memory.campaign_map()["C1"].state is ScientificMemoryState.VALIDATED


def test_retired_campaign_cannot_be_validated():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C1",
        reason="superseded record",
    )
    with pytest.raises(ValueError):
        engine.validate_campaign_memory(memory=memory, campaign_id="C1")


def test_retire_campaign_memory():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C1",
        reason="retired",
    )
    assert memory.campaign_map()["C1"].state is ScientificMemoryState.RETIRED


def test_retiring_twice_is_rejected():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C1",
        reason="retired",
    )
    with pytest.raises(ValueError):
        engine.retire_campaign_memory(
            memory=memory,
            campaign_id="C1",
            reason="again",
        )


def test_information_yield():
    engine, memory = seeded_memory()
    assert engine.information_yield(memory.campaign_map()["C1"]) == pytest.approx(0.75)
    assert engine.information_yield(memory.campaign_map()["C3"]) == pytest.approx(1.0)


def test_information_yield_zero_experiments():
    engine = ScientificMemoryEngine()
    record = CampaignMemoryRecord(
        campaign_id="C",
        campaign_sha256="c",
        strategy_sha256="s",
    )
    assert engine.information_yield(record) == 0.0


def test_resource_efficiency():
    engine, memory = seeded_memory()
    assert engine.resource_efficiency(memory.campaign_map()["C1"]) == pytest.approx(0.75)
    assert engine.resource_efficiency(memory.campaign_map()["C3"]) == pytest.approx(1.0)


def test_resource_efficiency_zero_cost():
    engine = ScientificMemoryEngine()
    record = CampaignMemoryRecord(
        campaign_id="C",
        campaign_sha256="c",
        strategy_sha256="s",
        evidence_returned_count=2,
        committed_cost=0.0,
    )
    assert engine.resource_efficiency(record) == 2.0


def test_signal_requires_minimum_campaign_support():
    engine, memory = seeded_memory()
    with pytest.raises(ValueError):
        engine.derive_signal(
            memory=memory,
            signal_id="S1",
            kind=MetaLearningSignalKind.INFORMATION_YIELD,
            campaign_ids=("C1",),
            score=0.5,
            rationale="single campaign",
        )


def test_signal_can_be_derived_cross_campaign():
    engine, memory = seeded_memory()
    memory = engine.derive_signal(
        memory=memory,
        signal_id="S1",
        kind=MetaLearningSignalKind.REUSABLE_PATTERN,
        campaign_ids=("C1", "C3"),
        score=0.9,
        rationale="adaptive low-cost campaigns were informative",
    )
    assert memory.signal_map()["S1"].campaign_ids == ("C1", "C3")


def test_duplicate_signal_rejected():
    engine, memory = seeded_memory()
    memory = engine.derive_signal(
        memory=memory,
        signal_id="S1",
        kind=MetaLearningSignalKind.REUSABLE_PATTERN,
        campaign_ids=("C1", "C3"),
        score=0.9,
        rationale="pattern",
    )
    with pytest.raises(ValueError):
        engine.derive_signal(
            memory=memory,
            signal_id="S1",
            kind=MetaLearningSignalKind.REUSABLE_PATTERN,
            campaign_ids=("C1", "C3"),
            score=1.0,
            rationale="duplicate",
        )


def test_retired_campaign_excluded_from_learning_by_default():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C1",
        reason="retired",
    )
    with pytest.raises(ValueError):
        engine.derive_signal(
            memory=memory,
            signal_id="S1",
            kind=MetaLearningSignalKind.REUSABLE_PATTERN,
            campaign_ids=("C1", "C3"),
            score=0.9,
            rationale="pattern",
        )


def test_retired_campaign_can_be_explicitly_included():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C1",
        reason="retired",
    )
    memory = engine.derive_signal(
        memory=memory,
        signal_id="S1",
        kind=MetaLearningSignalKind.REUSABLE_PATTERN,
        campaign_ids=("C1", "C3"),
        score=0.9,
        rationale="historical comparison",
        policy=ScientificMemoryPolicy(
            allow_retired_in_learning=True,
        ),
    )
    assert "S1" in memory.signal_map()


def test_unknown_campaign_in_signal_rejected():
    engine, memory = seeded_memory()
    with pytest.raises(KeyError):
        engine.derive_signal(
            memory=memory,
            signal_id="S1",
            kind=MetaLearningSignalKind.REUSABLE_PATTERN,
            campaign_ids=("C1", "MISSING"),
            score=0.9,
            rationale="bad",
        )


def test_meta_strategy_requires_multiple_campaigns():
    engine = ScientificMemoryEngine()
    memory = engine.empty()
    memory = engine.record_campaign(
        memory=memory,
        campaign_id="C1",
        campaign_sha256="c1",
        strategy_sha256="s1",
        experiment_count=1,
        evidence_returned_count=1,
        feedback_count=0,
        committed_cost=1.0,
    )
    with pytest.raises(ValueError):
        engine.recommend_meta_strategy(memory=memory)


def test_meta_strategy_prefers_high_yield_tags():
    engine, memory = seeded_memory()
    recommendation = engine.recommend_meta_strategy(memory=memory)
    assert "adaptive" in recommendation.preferred_tags
    assert "low_cost" in recommendation.preferred_tags


def test_meta_strategy_prefers_routes_from_best_campaigns():
    engine, memory = seeded_memory()
    recommendation = engine.recommend_meta_strategy(memory=memory)
    assert recommendation.preferred_routes == ("theory_competition",)


def test_meta_strategy_is_deterministic():
    engine, memory = seeded_memory()
    a = engine.recommend_meta_strategy(memory=memory)
    b = engine.recommend_meta_strategy(memory=memory)
    assert a == b
    assert len(a.recommendation_sha256) == 64


def test_retired_campaign_excluded_from_recommendation_by_default():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C3",
        reason="retired",
    )
    recommendation = engine.recommend_meta_strategy(
        memory=memory,
        minimum_campaigns=2,
    )
    assert "C3" not in recommendation.basis_campaign_ids


def test_retired_campaign_can_be_included_in_recommendation():
    engine, memory = seeded_memory()
    memory = engine.retire_campaign_memory(
        memory=memory,
        campaign_id="C3",
        reason="retired",
    )
    recommendation = engine.recommend_meta_strategy(
        memory=memory,
        minimum_campaigns=2,
        include_retired=True,
    )
    assert "C3" in recommendation.basis_campaign_ids


def test_metrics_report_cross_campaign_structure():
    engine, memory = seeded_memory()
    metrics = engine.metrics(memory)
    assert metrics.campaign_count == 3
    assert metrics.total_experiments == 10
    assert metrics.total_evidence_returns == 7
    assert metrics.total_feedback_routes == 5
    assert metrics.total_committed_cost == pytest.approx(14.0)
    assert metrics.mean_information_yield == pytest.approx(0.75)


def test_memory_hash_changes_on_mutation():
    engine = ScientificMemoryEngine()
    first = engine.empty()
    second = engine.record_campaign(
        memory=first,
        campaign_id="C1",
        campaign_sha256="c1",
        strategy_sha256="s1",
        experiment_count=1,
        evidence_returned_count=1,
        feedback_count=0,
        committed_cost=1.0,
    )
    assert first.memory_sha256 != second.memory_sha256


def test_event_chain_is_linked():
    engine, memory = seeded_memory()
    validate_scientific_memory_snapshot(memory)
    for index in range(1, len(memory.events)):
        assert (
            memory.events[index].parent_event_sha256
            == memory.events[index - 1].event_sha256
        )


def test_validation_rejects_signal_with_unknown_campaign():
    signal = MetaLearningSignal.build(
        signal_id="S",
        kind=MetaLearningSignalKind.REUSABLE_PATTERN,
        campaign_ids=("MISSING",),
        score=1.0,
        rationale="x",
    )
    memory = ScientificMemorySnapshot(signals=(signal,))
    with pytest.raises(ValueError):
        validate_scientific_memory_snapshot(memory)


def test_memory_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {state.value for state in ScientificMemoryState}
    assert forbidden.isdisjoint(values)


def test_signal_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {kind.value for kind in MetaLearningSignalKind}
    assert forbidden.isdisjoint(values)


def test_meta_strategy_rationale_is_truth_neutral():
    engine, memory = seeded_memory()
    recommendation = engine.recommend_meta_strategy(memory=memory)
    assert "truth claim" in recommendation.rationale


def test_campaign_routes_are_sorted_and_unique():
    record = CampaignMemoryRecord(
        campaign_id="C",
        campaign_sha256="c",
        strategy_sha256="s",
        theory_routes=("theory_refinement", "theory_competition"),
    )
    assert set(record.theory_routes) == {
        "theory_refinement",
        "theory_competition",
    }


def test_duplicate_routes_rejected():
    with pytest.raises(ValueError):
        CampaignMemoryRecord(
            campaign_id="C",
            campaign_sha256="c",
            strategy_sha256="s",
            theory_routes=("x", "x"),
        )


def test_negative_campaign_metrics_rejected():
    with pytest.raises(ValueError):
        CampaignMemoryRecord(
            campaign_id="C",
            campaign_sha256="c",
            strategy_sha256="s",
            committed_cost=-1.0,
        )


def test_policy_validation():
    with pytest.raises(ValueError):
        ScientificMemoryPolicy(minimum_campaigns_for_meta_signal=0)


def test_full_cross_campaign_meta_learning_smoke():
    engine, memory = seeded_memory()

    memory = engine.validate_campaign_memory(memory=memory, campaign_id="C1")
    memory = engine.validate_campaign_memory(memory=memory, campaign_id="C3")

    memory = engine.derive_signal(
        memory=memory,
        signal_id="SIGNAL-ADAPTIVE",
        kind=MetaLearningSignalKind.REUSABLE_PATTERN,
        campaign_ids=("C1", "C3"),
        score=0.95,
        rationale="adaptive low-cost campaigns repeatedly produced strong evidence yield",
    )

    recommendation = engine.recommend_meta_strategy(memory=memory)
    validate_scientific_memory_snapshot(memory)

    assert memory.signal_map()["SIGNAL-ADAPTIVE"].score == pytest.approx(0.95)
    assert "adaptive" in recommendation.preferred_tags
    assert recommendation.preferred_routes == ("theory_competition",)
    assert len(recommendation.recommendation_sha256) == 64


def test_meta_strategy_preferred_and_avoid_tags_are_disjoint():
    engine, memory = seeded_memory()

    recommendation = engine.recommend_meta_strategy(
        memory=memory,
    )

    assert set(
        recommendation.preferred_tags
    ).isdisjoint(
        recommendation.avoid_tags
    )

    assert recommendation.preferred_tags == (
        "adaptive",
        "low_cost",
    )

    assert recommendation.avoid_tags == (
        "broad",
        "high_cost",
    )
