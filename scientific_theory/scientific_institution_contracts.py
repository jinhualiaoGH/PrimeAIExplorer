from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class MissionPortfolioState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    PAUSED = "paused"
    DEFERRED = "deferred"
    RETIRED = "retired"


class ScientificInstitutionState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


class ScientificInstitutionEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    PORTFOLIO_ADAPTED = "portfolio_adapted"
    MISSION_STATE_CHANGED = "mission_state_changed"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class ScientificInstitutionPolicy:
    minimum_active_missions: int = 1
    maximum_active_missions: int | None = None
    maximum_total_allocation: float | None = None
    strategic_value_weight: float = 1.0
    mission_diversity_weight: float = 1.0
    institutional_alignment_weight: float = 1.0
    coordination_value_weight: float = 1.0
    memory_support_weight: float = 1.0
    cost_weight: float = 0.0
    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.minimum_active_missions < 0:
            raise ValueError("minimum_active_missions must be >= 0.")
        if (
            self.maximum_active_missions is not None
            and self.maximum_active_missions < self.minimum_active_missions
        ):
            raise ValueError(
                "maximum_active_missions must be >= minimum_active_missions."
            )
        if (
            self.maximum_total_allocation is not None
            and self.maximum_total_allocation < 0
        ):
            raise ValueError("maximum_total_allocation must be >= 0.")

        for name, value in (
            ("strategic_value_weight", self.strategic_value_weight),
            ("mission_diversity_weight", self.mission_diversity_weight),
            ("institutional_alignment_weight", self.institutional_alignment_weight),
            ("coordination_value_weight", self.coordination_value_weight),
            ("memory_support_weight", self.memory_support_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")


@dataclass(frozen=True)
class ScientificMissionPortfolioEntry:
    mission_id: str
    objective: str
    state: MissionPortfolioState = MissionPortfolioState.PROPOSED
    strategic_value: float = 0.0
    diversity_value: float = 0.0
    institutional_alignment: float = 0.0
    coordination_value: float = 0.0
    memory_support: float = 0.0
    estimated_allocation: float = 0.0
    portfolio_score: float | None = None
    domains: Tuple[str, ...] = ()
    complementary_mission_ids: Tuple[str, ...] = ()
    conflicting_mission_ids: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.mission_id or not self.mission_id.strip():
            raise ValueError("mission_id must be non-empty.")
        if not self.objective or not self.objective.strip():
            raise ValueError("objective must be non-empty.")

        for name, value in (
            ("strategic_value", self.strategic_value),
            ("diversity_value", self.diversity_value),
            ("institutional_alignment", self.institutional_alignment),
            ("coordination_value", self.coordination_value),
            ("memory_support", self.memory_support),
            ("estimated_allocation", self.estimated_allocation),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        if len(set(self.domains)) != len(self.domains):
            raise ValueError("domains must be unique.")
        if len(set(self.complementary_mission_ids)) != len(
            self.complementary_mission_ids
        ):
            raise ValueError("complementary_mission_ids must be unique.")
        if len(set(self.conflicting_mission_ids)) != len(
            self.conflicting_mission_ids
        ):
            raise ValueError("conflicting_mission_ids must be unique.")
        if self.mission_id in self.complementary_mission_ids:
            raise ValueError("mission cannot complement itself.")
        if self.mission_id in self.conflicting_mission_ids:
            raise ValueError("mission cannot conflict with itself.")
        if set(self.complementary_mission_ids) & set(self.conflicting_mission_ids):
            raise ValueError(
                "a mission cannot be both complementary and conflicting."
            )


@dataclass(frozen=True)
class ScientificInstitutionEvent:
    sequence: int
    kind: ScientificInstitutionEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: ScientificInstitutionEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "ScientificInstitutionEvent":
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
        return ScientificInstitutionEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificInstitutionRecord:
    institution_id: str
    mission_memory_sha256: str
    state: ScientificInstitutionState
    missions: Tuple[ScientificMissionPortfolioEntry, ...]
    events: Tuple[ScientificInstitutionEvent, ...] = ()
    institution_sha256: str = ""

    def mission_map(self) -> Mapping[str, ScientificMissionPortfolioEntry]:
        return {
            mission.mission_id: mission
            for mission in self.missions
        }


@dataclass(frozen=True)
class ScientificInstitutionMetrics:
    mission_count: int
    active_count: int
    paused_count: int
    deferred_count: int
    retired_count: int
    active_total_allocation: float
    active_domain_count: int
    mean_active_portfolio_score: float | None


@dataclass(frozen=True)
class InstitutionPortfolioAdaptationResult:
    institution: ScientificInstitutionRecord
    active_mission_ids: Tuple[str, ...]
    deferred_mission_ids: Tuple[str, ...]
    metrics: ScientificInstitutionMetrics
