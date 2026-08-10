from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json

from .experiment_execution_contracts import (
    EvidenceReturnEnvelope,
    EvidenceReturnState,
    ExecutionPlan,
    ExperimentExecutionEvent,
    ExperimentExecutionEventKind,
    ExperimentExecutionMetrics,
    ExperimentExecutionPolicy,
    ExperimentExecutionRecord,
    ExperimentExecutionState,
    ObservationRecord,
)


class ExperimentExecutionEngine:
    """Govern execution and evidence return without interpreting scientific truth."""

    def register(
        self,
        *,
        execution_id: str,
        experiment_id: str,
        strategy_sha256: str,
        resource_budget: float | None = None,
        metadata: dict[str, str] | None = None,
        reason: str = "execution plan registered",
    ) -> ExperimentExecutionRecord:
        plan = ExecutionPlan(
            execution_id=execution_id,
            experiment_id=experiment_id,
            strategy_sha256=strategy_sha256,
            resource_budget=resource_budget,
            metadata=tuple(sorted((metadata or {}).items())),
        )
        record = ExperimentExecutionRecord(
            plan=plan,
            state=ExperimentExecutionState.PLANNED,
        )
        return self._append_event(
            record,
            kind=ExperimentExecutionEventKind.REGISTERED,
            detail=reason,
        )

    def start(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str = "execution started",
        policy: ExperimentExecutionPolicy | None = None,
    ) -> ExperimentExecutionRecord:
        policy = policy or ExperimentExecutionPolicy()
        if record.state is ExperimentExecutionState.RUNNING:
            raise ValueError("execution is already running.")
        if record.state is ExperimentExecutionState.COMPLETED:
            raise ValueError("completed execution cannot be restarted.")
        if record.state is ExperimentExecutionState.FAILED and not policy.allow_restart_after_failure:
            raise ValueError("policy does not allow restart after failure.")
        if record.state is ExperimentExecutionState.CANCELLED and not policy.allow_restart_after_cancel:
            raise ValueError("policy does not allow restart after cancellation.")

        updated = replace(record, state=ExperimentExecutionState.RUNNING)
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.STARTED,
            detail=reason,
        )

    def record_observation(
        self,
        *,
        record: ExperimentExecutionRecord,
        observation_id: str,
        payload_sha256: str,
        summary: str,
        resource_cost: float = 0.0,
        metadata: dict[str, str] | None = None,
        reason: str = "observation recorded",
    ) -> ExperimentExecutionRecord:
        if record.state is not ExperimentExecutionState.RUNNING:
            raise ValueError("observations may only be recorded while running.")
        if observation_id in record.observation_map():
            raise ValueError(f"duplicate observation_id: {observation_id}")

        observation = ObservationRecord(
            observation_id=observation_id,
            execution_id=record.plan.execution_id,
            payload_sha256=payload_sha256,
            summary=summary,
            resource_cost=float(resource_cost),
            metadata=tuple(sorted((metadata or {}).items())),
        )

        total_cost = (
            sum(obs.resource_cost for obs in record.observations)
            + observation.resource_cost
        )
        if (
            record.plan.resource_budget is not None
            and total_cost > record.plan.resource_budget
        ):
            raise ValueError("observation would exceed resource budget.")

        updated = replace(
            record,
            observations=tuple(
                sorted(
                    (*record.observations, observation),
                    key=lambda obs: obs.observation_id,
                )
            ),
        )
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.OBSERVATION_RECORDED,
            detail=f"{reason}; observation_id={observation_id}",
        )

    def complete(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str = "execution completed",
        policy: ExperimentExecutionPolicy | None = None,
    ) -> ExperimentExecutionRecord:
        policy = policy or ExperimentExecutionPolicy()
        if record.state is not ExperimentExecutionState.RUNNING:
            raise ValueError("only running execution can complete.")
        if policy.require_observation_before_completion and not record.observations:
            raise ValueError("completion requires at least one observation.")
        updated = replace(record, state=ExperimentExecutionState.COMPLETED)
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.COMPLETED,
            detail=reason,
        )

    def fail(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str,
    ) -> ExperimentExecutionRecord:
        if record.state is not ExperimentExecutionState.RUNNING:
            raise ValueError("only running execution can fail.")
        updated = replace(record, state=ExperimentExecutionState.FAILED)
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.FAILED,
            detail=reason,
        )

    def cancel(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str,
    ) -> ExperimentExecutionRecord:
        if record.state not in {
            ExperimentExecutionState.PLANNED,
            ExperimentExecutionState.RUNNING,
        }:
            raise ValueError("only planned or running execution can be cancelled.")
        updated = replace(record, state=ExperimentExecutionState.CANCELLED)
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.CANCELLED,
            detail=reason,
        )

    def capture_evidence(
        self,
        *,
        record: ExperimentExecutionRecord,
        evidence_id: str,
        note: str = "",
    ) -> ExperimentExecutionRecord:
        if record.state is not ExperimentExecutionState.COMPLETED:
            raise ValueError("evidence can only be captured from completed execution.")
        if record.evidence is not None:
            raise ValueError("evidence already exists for execution.")

        observation_ids = tuple(
            obs.observation_id for obs in record.observations
        )
        payload = {
            "evidence_id": evidence_id,
            "execution_id": record.plan.execution_id,
            "experiment_id": record.plan.experiment_id,
            "observation_ids": list(observation_ids),
            "observation_payloads": [
                obs.payload_sha256 for obs in record.observations
            ],
        }
        evidence_sha256 = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

        envelope = EvidenceReturnEnvelope(
            evidence_id=evidence_id,
            execution_id=record.plan.execution_id,
            experiment_id=record.plan.experiment_id,
            observation_ids=observation_ids,
            state=EvidenceReturnState.CAPTURED,
            evidence_sha256=evidence_sha256,
            note=note,
        )
        return self._seal(replace(record, evidence=envelope))

    def validate_evidence(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str = "evidence validated",
    ) -> ExperimentExecutionRecord:
        if record.evidence is None:
            raise ValueError("no evidence envelope exists.")
        if record.evidence.state is not EvidenceReturnState.CAPTURED:
            raise ValueError("only captured evidence can be validated.")

        updated = replace(
            record,
            evidence=replace(
                record.evidence,
                state=EvidenceReturnState.VALIDATED,
            ),
        )
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.EVIDENCE_VALIDATED,
            detail=reason,
        )

    def reject_evidence(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str,
    ) -> ExperimentExecutionRecord:
        if record.evidence is None:
            raise ValueError("no evidence envelope exists.")
        if record.evidence.state is EvidenceReturnState.RETURNED:
            raise ValueError("returned evidence cannot be rejected.")

        updated = replace(
            record,
            evidence=replace(
                record.evidence,
                state=EvidenceReturnState.REJECTED,
                note=reason,
            ),
        )
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.EVIDENCE_REJECTED,
            detail=reason,
        )

    def return_evidence(
        self,
        *,
        record: ExperimentExecutionRecord,
        reason: str = "evidence returned to scientific reasoning layer",
        policy: ExperimentExecutionPolicy | None = None,
    ) -> ExperimentExecutionRecord:
        policy = policy or ExperimentExecutionPolicy()
        if record.evidence is None:
            raise ValueError("no evidence envelope exists.")
        if record.evidence.state is EvidenceReturnState.REJECTED:
            raise ValueError("rejected evidence cannot be returned.")
        if (
            policy.require_validation_before_return
            and record.evidence.state is not EvidenceReturnState.VALIDATED
        ):
            raise ValueError("policy requires evidence validation before return.")

        updated = replace(
            record,
            evidence=replace(
                record.evidence,
                state=EvidenceReturnState.RETURNED,
            ),
        )
        return self._append_event(
            updated,
            kind=ExperimentExecutionEventKind.EVIDENCE_RETURNED,
            detail=reason,
        )

    def metrics(
        self,
        record: ExperimentExecutionRecord,
    ) -> ExperimentExecutionMetrics:
        return ExperimentExecutionMetrics(
            observation_count=len(record.observations),
            total_resource_cost=sum(
                obs.resource_cost for obs in record.observations
            ),
            has_evidence=record.evidence is not None,
            evidence_returned=(
                record.evidence is not None
                and record.evidence.state is EvidenceReturnState.RETURNED
            ),
        )

    def _append_event(
        self,
        record: ExperimentExecutionRecord,
        *,
        kind: ExperimentExecutionEventKind,
        detail: str,
    ) -> ExperimentExecutionRecord:
        parent = record.events[-1].event_sha256 if record.events else None
        event = ExperimentExecutionEvent.build(
            sequence=len(record.events) + 1,
            kind=kind,
            execution_id=record.plan.execution_id,
            detail=detail,
            parent_event_sha256=parent,
        )
        return self._seal(
            replace(record, events=(*record.events, event))
        )

    @staticmethod
    def _seal(
        record: ExperimentExecutionRecord,
    ) -> ExperimentExecutionRecord:
        payload = {
            "plan": {
                "execution_id": record.plan.execution_id,
                "experiment_id": record.plan.experiment_id,
                "strategy_sha256": record.plan.strategy_sha256,
                "resource_budget": record.plan.resource_budget,
                "metadata": list(record.plan.metadata),
            },
            "state": record.state.value,
            "observations": [
                {
                    "observation_id": obs.observation_id,
                    "execution_id": obs.execution_id,
                    "payload_sha256": obs.payload_sha256,
                    "summary": obs.summary,
                    "resource_cost": obs.resource_cost,
                    "metadata": list(obs.metadata),
                }
                for obs in record.observations
            ],
            "evidence": (
                None
                if record.evidence is None
                else {
                    "evidence_id": record.evidence.evidence_id,
                    "execution_id": record.evidence.execution_id,
                    "experiment_id": record.evidence.experiment_id,
                    "observation_ids": list(record.evidence.observation_ids),
                    "state": record.evidence.state.value,
                    "evidence_sha256": record.evidence.evidence_sha256,
                    "note": record.evidence.note,
                }
            ),
            "events": [event.event_sha256 for event in record.events],
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return replace(record, execution_sha256=digest)
