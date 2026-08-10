from __future__ import annotations

from dataclasses import replace

import pytest

from scientific_theory import (
    CampaignExperiment,
    CampaignExperimentState,
    EvidenceFeedbackRoute,
    ScientificCampaignEngine,
    ScientificCampaignPolicy,
    ScientificCampaignRecord,
    ScientificCampaignState,
    validate_scientific_campaign_record,
)


def campaign_experiments():
    return (
        CampaignExperiment(
            experiment_id="EXP-A",
            estimated_cost=2.0,
        ),
        CampaignExperiment(
            experiment_id="EXP-B",
            estimated_cost=3.0,
            depends_on=("EXP-A",),
        ),
        CampaignExperiment(
            experiment_id="EXP-C",
            estimated_cost=4.0,
            depends_on=("EXP-A",),
        ),
    )


def registered_campaign(policy=None):
    engine = ScientificCampaignEngine()
    campaign = engine.register(
        campaign_id="CAMPAIGN-1",
        strategy_sha256="strategy-n8",
        experiments=campaign_experiments(),
        policy=policy,
    )
    return engine, campaign


def active_campaign():
    engine, campaign = registered_campaign()
    return engine, engine.start(campaign=campaign)


def test_register_creates_planned_campaign():
    engine, campaign = registered_campaign()
    assert campaign.state is ScientificCampaignState.PLANNED
    assert len(campaign.campaign_sha256) == 64


def test_root_experiment_is_ready_after_registration():
    engine, campaign = registered_campaign()
    assert (
        campaign.experiment_map()["EXP-A"].state
        is CampaignExperimentState.READY
    )
    assert (
        campaign.experiment_map()["EXP-B"].state
        is CampaignExperimentState.PENDING
    )


def test_duplicate_experiment_rejected():
    engine = ScientificCampaignEngine()
    with pytest.raises(ValueError):
        engine.register(
            campaign_id="C",
            strategy_sha256="S",
            experiments=(
                CampaignExperiment("E", 1.0),
                CampaignExperiment("E", 2.0),
            ),
        )


def test_unknown_dependency_rejected():
    engine = ScientificCampaignEngine()
    with pytest.raises(ValueError):
        engine.register(
            campaign_id="C",
            strategy_sha256="S",
            experiments=(
                CampaignExperiment("E", 1.0, depends_on=("MISSING",)),
            ),
        )


def test_dependency_cycle_rejected():
    engine = ScientificCampaignEngine()
    with pytest.raises(ValueError):
        engine.register(
            campaign_id="C",
            strategy_sha256="S",
            experiments=(
                CampaignExperiment("A", 1.0, depends_on=("B",)),
                CampaignExperiment("B", 1.0, depends_on=("A",)),
            ),
        )


def test_maximum_experiment_policy_enforced():
    with pytest.raises(ValueError):
        registered_campaign(
            ScientificCampaignPolicy(maximum_experiments=2)
        )


def test_maximum_total_cost_policy_enforced():
    with pytest.raises(ValueError):
        registered_campaign(
            ScientificCampaignPolicy(maximum_total_cost=8.0)
        )


def test_campaign_start():
    engine, campaign = registered_campaign()
    campaign = engine.start(campaign=campaign)
    assert campaign.state is ScientificCampaignState.ACTIVE


def test_nonplanned_campaign_cannot_start():
    engine, campaign = active_campaign()
    with pytest.raises(ValueError):
        engine.start(campaign=campaign)


def test_pause_and_resume():
    engine, campaign = active_campaign()
    campaign = engine.pause(campaign=campaign)
    assert campaign.state is ScientificCampaignState.PAUSED
    campaign = engine.resume(campaign=campaign)
    assert campaign.state is ScientificCampaignState.ACTIVE


def test_pause_resume_can_be_disabled():
    engine, campaign = active_campaign()
    with pytest.raises(ValueError):
        engine.pause(
            campaign=campaign,
            policy=ScientificCampaignPolicy(allow_pause_resume=False),
        )


def test_advance_reports_ready_experiments():
    engine, campaign = active_campaign()
    result = engine.advance(campaign=campaign)
    assert result.ready_experiment_ids == ("EXP-A",)


def test_dispatch_requires_active_campaign():
    engine, campaign = registered_campaign()
    with pytest.raises(ValueError):
        engine.dispatch(
            campaign=campaign,
            experiment_id="EXP-A",
            execution_id="EXEC-A",
        )


def test_only_ready_experiment_can_dispatch():
    engine, campaign = active_campaign()
    with pytest.raises(ValueError):
        engine.dispatch(
            campaign=campaign,
            experiment_id="EXP-B",
            execution_id="EXEC-B",
        )


def test_dispatch_records_execution_id():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    item = campaign.experiment_map()["EXP-A"]
    assert item.state is CampaignExperimentState.DISPATCHED
    assert item.execution_id == "EXEC-A"


def test_evidence_ingestion_requires_dispatched_experiment():
    engine, campaign = active_campaign()
    with pytest.raises(ValueError):
        engine.ingest_evidence(
            campaign=campaign,
            experiment_id="EXP-A",
            execution_id="EXEC-A",
            evidence_id="EVID-A",
            evidence_sha256="hash-a",
        )


def test_evidence_execution_identity_is_checked():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    with pytest.raises(ValueError):
        engine.ingest_evidence(
            campaign=campaign,
            experiment_id="EXP-A",
            execution_id="WRONG",
            evidence_id="EVID-A",
            evidence_sha256="hash-a",
        )


def test_returned_evidence_unlocks_dependents():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.ingest_evidence(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
        evidence_id="EVID-A",
        evidence_sha256="hash-a",
    )
    result = engine.advance(campaign=campaign)
    assert result.ready_experiment_ids == ("EXP-B", "EXP-C")


def test_evidence_routing_preserves_provenance():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.ingest_evidence(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
        evidence_id="EVID-A",
        evidence_sha256="hash-a",
    )
    campaign = engine.route_feedback(
        campaign=campaign,
        evidence_id="EVID-A",
        route=EvidenceFeedbackRoute.THEORY_COMPETITION,
        rationale="compare competing theories under returned observation",
    )
    feedback = campaign.feedback[0]
    assert feedback.experiment_id == "EXP-A"
    assert feedback.evidence_sha256 == "hash-a"
    assert len(feedback.feedback_sha256) == 64


def test_evidence_cannot_be_routed_twice():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.ingest_evidence(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
        evidence_id="EVID-A",
        evidence_sha256="hash-a",
    )
    campaign = engine.route_feedback(
        campaign=campaign,
        evidence_id="EVID-A",
        route=EvidenceFeedbackRoute.THEORY_REFINEMENT,
        rationale="refinement input",
    )
    with pytest.raises(ValueError):
        engine.route_feedback(
            campaign=campaign,
            evidence_id="EVID-A",
            route=EvidenceFeedbackRoute.THEORY_LIFECYCLE,
            rationale="duplicate routing",
        )


def test_unknown_evidence_route_rejected():
    engine, campaign = active_campaign()
    with pytest.raises(KeyError):
        engine.route_feedback(
            campaign=campaign,
            evidence_id="MISSING",
            route=EvidenceFeedbackRoute.THEORY_PORTFOLIO,
            rationale="x",
        )


def test_failed_experiment_is_terminal_for_dependencies():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.mark_failed(
        campaign=campaign,
        experiment_id="EXP-A",
        reason="execution failure",
    )
    result = engine.advance(campaign=campaign)
    assert result.ready_experiment_ids == ("EXP-B", "EXP-C")


def test_skip_can_unlock_dependencies():
    engine, campaign = active_campaign()
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-A",
        reason="controlled skip",
    )
    result = engine.advance(campaign=campaign)
    assert result.ready_experiment_ids == ("EXP-B", "EXP-C")


def test_only_dispatched_experiment_can_fail():
    engine, campaign = active_campaign()
    with pytest.raises(ValueError):
        engine.mark_failed(
            campaign=campaign,
            experiment_id="EXP-A",
            reason="not dispatched",
        )


def test_metrics_track_campaign_progress():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    metrics = engine.metrics(campaign)
    assert metrics.experiment_count == 3
    assert metrics.dispatched_count == 1
    assert metrics.committed_cost == pytest.approx(2.0)


def test_completion_requires_all_terminal_and_minimum_evidence():
    engine, campaign = active_campaign()
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-A",
        reason="skip",
    )
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-B",
        reason="skip",
    )
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-C",
        reason="skip",
    )
    unchanged = engine.evaluate_stop(campaign=campaign)
    assert unchanged.state is ScientificCampaignState.ACTIVE


def test_campaign_completes_under_governed_stop_criteria():
    engine, campaign = active_campaign()
    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.ingest_evidence(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
        evidence_id="EVID-A",
        evidence_sha256="hash-a",
    )
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-B",
        reason="not needed",
    )
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-C",
        reason="not needed",
    )
    campaign = engine.evaluate_stop(campaign=campaign)
    assert campaign.state is ScientificCampaignState.COMPLETED


def test_manual_stop():
    engine, campaign = active_campaign()
    campaign = engine.stop(
        campaign=campaign,
        reason="scientific stopping criterion reached",
    )
    assert campaign.state is ScientificCampaignState.STOPPED


def test_cancel():
    engine, campaign = registered_campaign()
    campaign = engine.cancel(
        campaign=campaign,
        reason="campaign withdrawn",
    )
    assert campaign.state is ScientificCampaignState.CANCELLED


def test_campaign_hash_changes_on_mutation():
    engine, campaign = registered_campaign()
    first = campaign.campaign_sha256
    campaign = engine.start(campaign=campaign)
    assert campaign.campaign_sha256 != first


def test_event_chain_is_linked():
    engine, campaign = active_campaign()
    validate_scientific_campaign_record(campaign)
    for index in range(1, len(campaign.events)):
        assert (
            campaign.events[index].parent_event_sha256
            == campaign.events[index - 1].event_sha256
        )


def test_validation_rejects_incomplete_evidence_provenance():
    engine, campaign = registered_campaign()
    bad = replace(
        campaign.experiment_map()["EXP-A"],
        state=CampaignExperimentState.EVIDENCE_RETURNED,
    )
    experiments = tuple(
        bad if item.experiment_id == "EXP-A" else item
        for item in campaign.experiments
    )
    corrupted = replace(campaign, experiments=experiments)
    with pytest.raises(ValueError):
        validate_scientific_campaign_record(corrupted)


def test_campaign_and_feedback_vocabularies_do_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
        "theory_falsified",
    }
    campaign_values = {state.value for state in ScientificCampaignState}
    route_values = {route.value for route in EvidenceFeedbackRoute}
    assert forbidden.isdisjoint(campaign_values)
    assert forbidden.isdisjoint(route_values)


def test_full_campaign_feedback_loop_smoke():
    engine, campaign = active_campaign()

    campaign = engine.dispatch(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
    )
    campaign = engine.ingest_evidence(
        campaign=campaign,
        experiment_id="EXP-A",
        execution_id="EXEC-A",
        evidence_id="EVID-A",
        evidence_sha256="hash-a",
    )
    campaign = engine.route_feedback(
        campaign=campaign,
        evidence_id="EVID-A",
        route=EvidenceFeedbackRoute.THEORY_COMPETITION,
        rationale="returned evidence should inform N4 competition",
    )

    ready = engine.advance(campaign=campaign).ready_experiment_ids
    assert ready == ("EXP-B", "EXP-C")

    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-B",
        reason="campaign evidence already sufficient",
    )
    campaign = engine.skip(
        campaign=campaign,
        experiment_id="EXP-C",
        reason="campaign evidence already sufficient",
    )
    campaign = engine.evaluate_stop(campaign=campaign)

    validate_scientific_campaign_record(campaign)

    assert campaign.state is ScientificCampaignState.COMPLETED
    assert len(campaign.feedback) == 1
    assert campaign.feedback[0].route is EvidenceFeedbackRoute.THEORY_COMPETITION
