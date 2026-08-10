from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class ExperimentExecutionState(str, Enum):
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EvidenceReturnState(str, Enum):
    CAPTURED = "captured"
    VALIDATED = "validated"
    RETURNED = "returned"
    REJECTED = "rejected"


class ExperimentExecutionEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    OBSERVATION_RECORDED = "observation_recorded"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EVIDENCE_VALIDATED = "evidence_validated"
    EVIDENCE_RETURNED = "evidence_returned"
    EVIDENCE_REJECTED = "evidence_rejected"


@dataclass(frozen=True)
class ExperimentExecutionPolicy:
    allow_restart_after_failure: bool = False
    allow_restart_after_cancel: bool = False
    require_observation_before_completion: bool = True
    require_validation_before_return: bool = True

@dataclass(frozen=True)
class ExecutionPlan:
    execution_id: str
    experiment_id: str
    strategy_sha256: str
    resource_budget: float | None = None
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        for name, value in (
            ("execution_id", self.execution_id),
            ("experiment_id", self.experiment_id),
            ("strategy_sha256", self.strategy_sha256),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} must be non-empty.")
        if self.resource_budget is not None and self.resource_budget < 0:
            raise ValueError("resource_budget must be >= 0.")


@dataclass(frozen=True)
class ObservationRecord:
    observation_id: str
    execution_id: str
    payload_sha256: str
    summary: str
    resource_cost: float = 0.0
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.observation_id or not self.observation_id.strip():
            raise ValueError("observation_id must be non-empty.")
        if not self.execution_id or not self.execution_id.strip():
            raise ValueError("execution_id must be non-empty.")
        if not self.payload_sha256 or not self.payload_sha256.strip():
            raise ValueError("payload_sha256 must be non-empty.")
        if self.resource_cost < 0:
            raise ValueError("resource_cost must be >= 0.")


@dataclass(frozen=True)
class EvidenceReturnEnvelope:
    evidence_id: str
    execution_id: str
    experiment_id: str
    observation_ids: Tuple[str, ...]
    state: EvidenceReturnState
    evidence_sha256: str
    note: str = ""

    def __post_init__(self) -> None:
        if not self.evidence_id or not self.evidence_id.strip():
            raise ValueError("evidence_id must be non-empty.")
        if not self.execution_id or not self.execution_id.strip():
            raise ValueError("execution_id must be non-empty.")
        if not self.experiment_id or not self.experiment_id.strip():
            raise ValueError("experiment_id must be non-empty.")
        if len(set(self.observation_ids)) != len(self.observation_ids):
            raise ValueError("observation_ids must be unique.")


@dataclass(frozen=True)
class ExperimentExecutionEvent:
    sequence: int
    kind: ExperimentExecutionEventKind
    execution_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: ExperimentExecutionEventKind,
        execution_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "ExperimentExecutionEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "execution_id": execution_id,
            "detail": detail,
            "parent_event_sha256": parent_event_sha256,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return ExperimentExecutionEvent(
            sequence=sequence,
            kind=kind,
            execution_id=execution_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ExperimentExecutionRecord:
    plan: ExecutionPlan
    state: ExperimentExecutionState
    observations: Tuple[ObservationRecord, ...] = ()
    evidence: EvidenceReturnEnvelope | None = None
    events: Tuple[ExperimentExecutionEvent, ...] = ()
    execution_sha256: str = ""

    def observation_map(self) -> Mapping[str, ObservationRecord]:
        return {obs.observation_id: obs for obs in self.observations}


@dataclass(frozen=True)
class ExperimentExecutionMetrics:
    observation_count: int
    total_resource_cost: float
    has_evidence: bool
    evidence_returned: bool
