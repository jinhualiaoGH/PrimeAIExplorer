from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class DiscoveryLoopState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


class DiscoveryStage(str, Enum):
    MEMORY = "memory"
    THEORY_FORMATION = "theory_formation"
    THEORY_COMPETITION = "theory_competition"
    THEORY_REFINEMENT = "theory_refinement"
    EXPERIMENT_STRATEGY = "experiment_strategy"
    CAMPAIGN_ORCHESTRATION = "campaign_orchestration"
    EVIDENCE_FEEDBACK = "evidence_feedback"
    META_LEARNING = "meta_learning"
    PROGRAM_MISSION_STRATEGY = "program_mission_strategy"
    FEDERATED_GLOBAL_STRATEGY = "federated_global_strategy"


class LoopDecisionKind(str, Enum):
    ADVANCE = "advance"
    HOLD = "hold"
    REVISE = "revise"
    REPEAT = "repeat"
    ESCALATE = "escalate"
    TERMINATE = "terminate"


class DiscoveryLoopEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    STAGE_RECORDED = "stage_recorded"
    DECISION_RECORDED = "decision_recorded"
    LOOP_CLOSED = "loop_closed"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class DiscoveryLoopPolicy:
    require_stage_order: bool = True
    require_evidence_before_feedback: bool = True
    require_validation_before_close: bool = True
    allow_pause_resume: bool = True
    maximum_cycles: int | None = None

    def __post_init__(self) -> None:
        if self.maximum_cycles is not None and self.maximum_cycles < 1:
            raise ValueError("maximum_cycles must be >= 1 when provided.")


@dataclass(frozen=True)
class DiscoveryStageRecord:
    stage: DiscoveryStage
    artifact_id: str
    artifact_sha256: str
    validated: bool = False
    evidence_bearing: bool = False
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.artifact_id or not self.artifact_id.strip():
            raise ValueError("artifact_id must be non-empty.")

        if not self.artifact_sha256 or not self.artifact_sha256.strip():
            raise ValueError("artifact_sha256 must be non-empty.")


@dataclass(frozen=True)
class LoopDecision:
    decision_id: str
    kind: LoopDecisionKind
    rationale: str
    target_stage: DiscoveryStage | None = None
    decision_sha256: str = ""

    @staticmethod
    def build(
        *,
        decision_id: str,
        kind: LoopDecisionKind,
        rationale: str,
        target_stage: DiscoveryStage | None = None,
    ) -> "LoopDecision":
        if not decision_id or not decision_id.strip():
            raise ValueError("decision_id must be non-empty.")

        if not rationale or not rationale.strip():
            raise ValueError("rationale must be non-empty.")

        payload = {
            "decision_id": decision_id,
            "kind": kind.value,
            "rationale": rationale,
            "target_stage": (
                target_stage.value
                if target_stage is not None
                else None
            ),
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return LoopDecision(
            decision_id=decision_id,
            kind=kind,
            rationale=rationale,
            target_stage=target_stage,
            decision_sha256=digest,
        )


@dataclass(frozen=True)
class DiscoveryLoopEvent:
    sequence: int
    kind: DiscoveryLoopEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: DiscoveryLoopEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "DiscoveryLoopEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "subject_id": subject_id,
            "detail": detail,
            "parent_event_sha256": parent_event_sha256,
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return DiscoveryLoopEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class DiscoveryLoopRecord:
    loop_id: str
    scientific_memory_sha256: str
    state: DiscoveryLoopState
    cycle_index: int
    stages: Tuple[DiscoveryStageRecord, ...]
    decisions: Tuple[LoopDecision, ...] = ()
    events: Tuple[DiscoveryLoopEvent, ...] = ()
    loop_sha256: str = ""

    def stage_map(self) -> Mapping[DiscoveryStage, DiscoveryStageRecord]:
        return {item.stage: item for item in self.stages}

    def decision_map(self) -> Mapping[str, LoopDecision]:
        return {item.decision_id: item for item in self.decisions}


@dataclass(frozen=True)
class DiscoveryLoopMetrics:
    stage_count: int
    validated_stage_count: int
    evidence_stage_count: int
    decision_count: int
    cycle_index: int
    loop_closed: bool


@dataclass(frozen=True)
class DiscoveryLoopClosure:
    loop: DiscoveryLoopRecord
    next_memory_sha256: str
    metrics: DiscoveryLoopMetrics
