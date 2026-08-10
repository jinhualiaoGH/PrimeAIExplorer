from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple

class ResearchPriorityState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    DEFERRED = "deferred"
    RETIRED = "retired"

class ScientificProgramState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"

class ScientificProgramEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    PRIORITY_ADAPTED = "priority_adapted"
    PRIORITY_STATE_CHANGED = "priority_state_changed"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"

@dataclass(frozen=True)
class ScientificProgramPolicy:
    minimum_active_priorities: int = 1
    maximum_active_priorities: int | None = None
    maximum_total_allocation: float | None = None
    memory_weight: float = 1.0
    novelty_weight: float = 1.0
    strategic_value_weight: float = 1.0
    cost_weight: float = 0.0
    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.minimum_active_priorities < 0:
            raise ValueError("minimum_active_priorities must be >= 0.")
        if self.maximum_active_priorities is not None and self.maximum_active_priorities < self.minimum_active_priorities:
            raise ValueError("maximum_active_priorities must be >= minimum_active_priorities.")
        if self.maximum_total_allocation is not None and self.maximum_total_allocation < 0:
            raise ValueError("maximum_total_allocation must be >= 0.")
        for name, value in (
            ("memory_weight", self.memory_weight),
            ("novelty_weight", self.novelty_weight),
            ("strategic_value_weight", self.strategic_value_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

@dataclass(frozen=True)
class ResearchPriority:
    priority_id: str
    objective: str
    state: ResearchPriorityState = ResearchPriorityState.PROPOSED
    memory_support: float = 0.0
    novelty_score: float = 0.0
    strategic_value: float = 0.0
    estimated_allocation: float = 0.0
    priority_score: float | None = None
    preferred_tags: Tuple[str, ...] = ()
    avoid_tags: Tuple[str, ...] = ()
    preferred_routes: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.priority_id or not self.priority_id.strip():
            raise ValueError("priority_id must be non-empty.")
        if not self.objective or not self.objective.strip():
            raise ValueError("objective must be non-empty.")
        for name, value in (
            ("memory_support", self.memory_support),
            ("novelty_score", self.novelty_score),
            ("strategic_value", self.strategic_value),
            ("estimated_allocation", self.estimated_allocation),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")
        if set(self.preferred_tags) & set(self.avoid_tags):
            raise ValueError("preferred_tags and avoid_tags must be disjoint.")
        if len(set(self.preferred_tags)) != len(self.preferred_tags):
            raise ValueError("preferred_tags must be unique.")
        if len(set(self.avoid_tags)) != len(self.avoid_tags):
            raise ValueError("avoid_tags must be unique.")
        if len(set(self.preferred_routes)) != len(self.preferred_routes):
            raise ValueError("preferred_routes must be unique.")

@dataclass(frozen=True)
class ScientificProgramEvent:
    sequence: int
    kind: ScientificProgramEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(*, sequence: int, kind: ScientificProgramEventKind, subject_id: str, detail: str, parent_event_sha256: str | None) -> "ScientificProgramEvent":
        payload = {
            "sequence": sequence, "kind": kind.value, "subject_id": subject_id,
            "detail": detail, "parent_event_sha256": parent_event_sha256,
        }
        digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return ScientificProgramEvent(sequence, kind, subject_id, detail, parent_event_sha256, digest)

@dataclass(frozen=True)
class ScientificProgramRecord:
    program_id: str
    memory_sha256: str
    state: ScientificProgramState
    priorities: Tuple[ResearchPriority, ...]
    events: Tuple[ScientificProgramEvent, ...] = ()
    program_sha256: str = ""

    def priority_map(self) -> Mapping[str, ResearchPriority]:
        return {priority.priority_id: priority for priority in self.priorities}

@dataclass(frozen=True)
class ScientificProgramMetrics:
    priority_count: int
    proposed_count: int
    active_count: int
    deferred_count: int
    retired_count: int
    total_active_allocation: float
    mean_active_priority_score: float | None

@dataclass(frozen=True)
class PriorityAdaptationResult:
    program: ScientificProgramRecord
    active_priority_ids: Tuple[str, ...]
    deferred_priority_ids: Tuple[str, ...]
    metrics: ScientificProgramMetrics
