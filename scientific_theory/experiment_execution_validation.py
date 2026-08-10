from __future__ import annotations

from .experiment_execution_contracts import (
    EvidenceReturnState,
    ExperimentExecutionRecord,
    ExperimentExecutionState,
)


def validate_experiment_execution_record(
    record: ExperimentExecutionRecord,
) -> None:
    observation_ids = [
        obs.observation_id for obs in record.observations
    ]
    if len(observation_ids) != len(set(observation_ids)):
        raise ValueError("duplicate observation_id in execution record.")

    for obs in record.observations:
        if obs.execution_id != record.plan.execution_id:
            raise ValueError("observation execution_id mismatch.")

    previous = None
    hashes = set()
    for index, event in enumerate(record.events, start=1):
        if event.sequence != index:
            raise ValueError("execution event sequence is not contiguous.")
        if event.parent_event_sha256 != previous:
            raise ValueError("execution event hash-chain is broken.")
        if event.event_sha256 in hashes:
            raise ValueError("duplicate execution event hash.")
        if event.execution_id != record.plan.execution_id:
            raise ValueError("execution event execution_id mismatch.")
        hashes.add(event.event_sha256)
        previous = event.event_sha256

    if record.evidence is not None:
        if record.evidence.execution_id != record.plan.execution_id:
            raise ValueError("evidence execution_id mismatch.")
        if record.evidence.experiment_id != record.plan.experiment_id:
            raise ValueError("evidence experiment_id mismatch.")
        if tuple(observation_ids) != record.evidence.observation_ids:
            raise ValueError("evidence observation set does not match record.")
        if (
            record.evidence.state is EvidenceReturnState.RETURNED
            and record.state is not ExperimentExecutionState.COMPLETED
        ):
            raise ValueError("returned evidence must originate from completed execution.")


def validate_n9_public_api(module: object) -> None:
    required = (
        "ExperimentExecutionState",
        "EvidenceReturnState",
        "ExperimentExecutionEventKind",
        "ExperimentExecutionPolicy",
        "ExecutionPlan",
        "ObservationRecord",
        "EvidenceReturnEnvelope",
        "ExperimentExecutionEvent",
        "ExperimentExecutionRecord",
        "ExperimentExecutionMetrics",
        "ExperimentExecutionEngine",
        "validate_experiment_execution_record",
        "validate_n9_public_api",
    )

    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        raise AttributeError(
            "N9 public API missing: " + ", ".join(missing)
        )
