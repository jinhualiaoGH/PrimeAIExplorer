from __future__ import annotations

from dataclasses import replace

import pytest

from scientific_theory import (
    EvidenceReturnState,
    ExperimentExecutionEngine,
    ExperimentExecutionPolicy,
    ExperimentExecutionRecord,
    ExperimentExecutionState,
    ObservationRecord,
    validate_experiment_execution_record,
)


def registered_record(resource_budget=10.0):
    engine = ExperimentExecutionEngine()
    record = engine.register(
        execution_id="EXEC-1",
        experiment_id="EXP-1",
        strategy_sha256="abc123",
        resource_budget=resource_budget,
    )
    return engine, record


def running_record(resource_budget=10.0):
    engine, record = registered_record(resource_budget)
    return engine, engine.start(record=record)


def completed_record():
    engine, record = running_record()
    record = engine.record_observation(
        record=record,
        observation_id="OBS-1",
        payload_sha256="payload-1",
        summary="measurement",
        resource_cost=2.0,
    )
    record = engine.complete(record=record)
    return engine, record


def test_register_creates_planned_record():
    engine, record = registered_record()
    assert record.state is ExperimentExecutionState.PLANNED
    assert len(record.execution_sha256) == 64


def test_start_moves_to_running():
    engine, record = registered_record()
    record = engine.start(record=record)
    assert record.state is ExperimentExecutionState.RUNNING


def test_running_cannot_start_again():
    engine, record = running_record()
    with pytest.raises(ValueError):
        engine.start(record=record)


def test_completed_cannot_restart():
    engine, record = completed_record()
    with pytest.raises(ValueError):
        engine.start(record=record)


def test_failure_restart_blocked_by_default():
    engine, record = running_record()
    record = engine.fail(record=record, reason="failure")
    with pytest.raises(ValueError):
        engine.start(record=record)


def test_failure_restart_can_be_enabled():
    engine, record = running_record()
    record = engine.fail(record=record, reason="failure")
    record = engine.start(
        record=record,
        policy=ExperimentExecutionPolicy(
            allow_restart_after_failure=True
        ),
    )
    assert record.state is ExperimentExecutionState.RUNNING


def test_cancel_restart_blocked_by_default():
    engine, record = registered_record()
    record = engine.cancel(record=record, reason="cancel")
    with pytest.raises(ValueError):
        engine.start(record=record)


def test_cancel_restart_can_be_enabled():
    engine, record = registered_record()
    record = engine.cancel(record=record, reason="cancel")
    record = engine.start(
        record=record,
        policy=ExperimentExecutionPolicy(
            allow_restart_after_cancel=True
        ),
    )
    assert record.state is ExperimentExecutionState.RUNNING


def test_observation_only_while_running():
    engine, record = registered_record()
    with pytest.raises(ValueError):
        engine.record_observation(
            record=record,
            observation_id="OBS",
            payload_sha256="p",
            summary="x",
        )


def test_duplicate_observation_rejected():
    engine, record = running_record()
    record = engine.record_observation(
        record=record,
        observation_id="OBS",
        payload_sha256="p",
        summary="x",
    )
    with pytest.raises(ValueError):
        engine.record_observation(
            record=record,
            observation_id="OBS",
            payload_sha256="p2",
            summary="y",
        )


def test_resource_budget_enforced():
    engine, record = running_record(resource_budget=1.0)
    with pytest.raises(ValueError):
        engine.record_observation(
            record=record,
            observation_id="OBS",
            payload_sha256="p",
            summary="x",
            resource_cost=2.0,
        )


def test_completion_requires_observation_by_default():
    engine, record = running_record()
    with pytest.raises(ValueError):
        engine.complete(record=record)


def test_completion_can_allow_no_observation():
    engine, record = running_record()
    record = engine.complete(
        record=record,
        policy=ExperimentExecutionPolicy(
            require_observation_before_completion=False
        ),
    )
    assert record.state is ExperimentExecutionState.COMPLETED


def test_only_running_can_fail():
    engine, record = registered_record()
    with pytest.raises(ValueError):
        engine.fail(record=record, reason="failure")


def test_cancel_planned_or_running_only():
    engine, record = completed_record()
    with pytest.raises(ValueError):
        engine.cancel(record=record, reason="too late")


def test_capture_evidence_requires_completion():
    engine, record = running_record()
    with pytest.raises(ValueError):
        engine.capture_evidence(
            record=record,
            evidence_id="EVID-1",
        )


def test_capture_evidence_creates_deterministic_envelope():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    assert record.evidence is not None
    assert record.evidence.state is EvidenceReturnState.CAPTURED
    assert len(record.evidence.evidence_sha256) == 64
    assert record.evidence.observation_ids == ("OBS-1",)


def test_duplicate_evidence_capture_rejected():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    with pytest.raises(ValueError):
        engine.capture_evidence(
            record=record,
            evidence_id="EVID-2",
        )


def test_evidence_validation_transition():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.validate_evidence(record=record)
    assert record.evidence.state is EvidenceReturnState.VALIDATED


def test_return_requires_validation_by_default():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    with pytest.raises(ValueError):
        engine.return_evidence(record=record)


def test_return_without_validation_can_be_explicitly_allowed():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.return_evidence(
        record=record,
        policy=ExperimentExecutionPolicy(
            require_validation_before_return=False
        ),
    )
    assert record.evidence.state is EvidenceReturnState.RETURNED


def test_validated_evidence_can_be_returned():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.validate_evidence(record=record)
    record = engine.return_evidence(record=record)
    assert record.evidence.state is EvidenceReturnState.RETURNED


def test_rejected_evidence_cannot_be_returned():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.reject_evidence(
        record=record,
        reason="integrity failure",
    )
    with pytest.raises(ValueError):
        engine.return_evidence(record=record)


def test_returned_evidence_cannot_be_rejected():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.validate_evidence(record=record)
    record = engine.return_evidence(record=record)
    with pytest.raises(ValueError):
        engine.reject_evidence(
            record=record,
            reason="late rejection",
        )


def test_metrics_report_execution_structure():
    engine, record = completed_record()
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    metrics = engine.metrics(record)
    assert metrics.observation_count == 1
    assert metrics.total_resource_cost == pytest.approx(2.0)
    assert metrics.has_evidence
    assert not metrics.evidence_returned


def test_event_chain_is_linked():
    engine, record = completed_record()
    validate_experiment_execution_record(record)
    for index in range(1, len(record.events)):
        assert (
            record.events[index].parent_event_sha256
            == record.events[index - 1].event_sha256
        )


def test_execution_hash_changes_on_mutation():
    engine, record = registered_record()
    first = record.execution_sha256
    record = engine.start(record=record)
    assert record.execution_sha256 != first


def test_validation_rejects_mismatched_observation_execution_id():
    engine, record = registered_record()
    bad = ObservationRecord(
        observation_id="OBS",
        execution_id="OTHER",
        payload_sha256="p",
        summary="x",
    )
    record = replace(record, observations=(bad,))
    with pytest.raises(ValueError):
        validate_experiment_execution_record(record)


def test_execution_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {state.value for state in ExperimentExecutionState}
    assert forbidden.isdisjoint(values)


def test_evidence_state_vocabulary_does_not_assert_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {state.value for state in EvidenceReturnState}
    assert forbidden.isdisjoint(values)


def test_full_execution_to_evidence_return_smoke():
    engine, record = registered_record(resource_budget=5.0)
    record = engine.start(record=record)
    record = engine.record_observation(
        record=record,
        observation_id="OBS-1",
        payload_sha256="payload-1",
        summary="measurement",
        resource_cost=2.0,
    )
    record = engine.complete(record=record)
    record = engine.capture_evidence(
        record=record,
        evidence_id="EVID-1",
    )
    record = engine.validate_evidence(record=record)
    record = engine.return_evidence(record=record)

    validate_experiment_execution_record(record)

    assert record.state is ExperimentExecutionState.COMPLETED
    assert record.evidence.state is EvidenceReturnState.RETURNED
    assert engine.metrics(record).evidence_returned
