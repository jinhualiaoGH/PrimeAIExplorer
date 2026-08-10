from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class ScientificCampaignState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


class CampaignExperimentState(str, Enum):
    PENDING = "pending"
    READY = "ready"
    DISPATCHED = "dispatched"
    EVIDENCE_RETURNED = "evidence_returned"
    SKIPPED = "skipped"
    FAILED = "failed"


class EvidenceFeedbackRoute(str, Enum):
    THEORY_COMPETITION = "theory_competition"
    THEORY_REFINEMENT = "theory_refinement"
    THEORY_LIFECYCLE = "theory_lifecycle"
    THEORY_PORTFOLIO = "theory_portfolio"


class ScientificCampaignEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    PAUSED = "paused"
    RESUMED = "resumed"
    EXPERIMENT_DISPATCHED = "experiment_dispatched"
    EVIDENCE_INGESTED = "evidence_ingested"
    FEEDBACK_ROUTED = "feedback_routed"
    EXPERIMENT_SKIPPED = "experiment_skipped"
    EXPERIMENT_FAILED = "experiment_failed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class ScientificCampaignPolicy:
    maximum_total_cost: float | None = None
    maximum_experiments: int | None = None
    minimum_evidence_returns: int = 1
    stop_when_all_terminal: bool = True
    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.maximum_total_cost is not None and self.maximum_total_cost < 0:
            raise ValueError("maximum_total_cost must be >= 0.")
        if self.maximum_experiments is not None and self.maximum_experiments < 1:
            raise ValueError("maximum_experiments must be >= 1.")
        if self.minimum_evidence_returns < 0:
            raise ValueError("minimum_evidence_returns must be >= 0.")


@dataclass(frozen=True)
class CampaignExperiment:
    experiment_id: str
    estimated_cost: float
    depends_on: Tuple[str, ...] = ()
    state: CampaignExperimentState = CampaignExperimentState.PENDING
    execution_id: str | None = None
    evidence_id: str | None = None
    evidence_sha256: str | None = None
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.experiment_id or not self.experiment_id.strip():
            raise ValueError("experiment_id must be non-empty.")
        if self.estimated_cost < 0:
            raise ValueError("estimated_cost must be >= 0.")
        if self.experiment_id in self.depends_on:
            raise ValueError("experiment cannot depend on itself.")
        if len(set(self.depends_on)) != len(self.depends_on):
            raise ValueError("depends_on must contain unique experiment ids.")


@dataclass(frozen=True)
class EvidenceFeedbackRecord:
    evidence_id: str
    experiment_id: str
    evidence_sha256: str
    route: EvidenceFeedbackRoute
    rationale: str
    feedback_sha256: str

    @staticmethod
    def build(
        *,
        evidence_id: str,
        experiment_id: str,
        evidence_sha256: str,
        route: EvidenceFeedbackRoute,
        rationale: str,
    ) -> "EvidenceFeedbackRecord":
        payload = {
            "evidence_id": evidence_id,
            "experiment_id": experiment_id,
            "evidence_sha256": evidence_sha256,
            "route": route.value,
            "rationale": rationale,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return EvidenceFeedbackRecord(
            evidence_id=evidence_id,
            experiment_id=experiment_id,
            evidence_sha256=evidence_sha256,
            route=route,
            rationale=rationale,
            feedback_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificCampaignEvent:
    sequence: int
    kind: ScientificCampaignEventKind
    campaign_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: ScientificCampaignEventKind,
        campaign_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "ScientificCampaignEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "campaign_id": campaign_id,
            "detail": detail,
            "parent_event_sha256": parent_event_sha256,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return ScientificCampaignEvent(
            sequence=sequence,
            kind=kind,
            campaign_id=campaign_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificCampaignRecord:
    campaign_id: str
    strategy_sha256: str
    state: ScientificCampaignState
    experiments: Tuple[CampaignExperiment, ...]
    feedback: Tuple[EvidenceFeedbackRecord, ...] = ()
    events: Tuple[ScientificCampaignEvent, ...] = ()
    campaign_sha256: str = ""

    def experiment_map(self) -> Mapping[str, CampaignExperiment]:
        return {item.experiment_id: item for item in self.experiments}


@dataclass(frozen=True)
class ScientificCampaignMetrics:
    experiment_count: int
    ready_count: int
    dispatched_count: int
    evidence_returned_count: int
    terminal_count: int
    feedback_count: int
    committed_cost: float
    completed_fraction: float


@dataclass(frozen=True)
class CampaignAdvanceResult:
    campaign: ScientificCampaignRecord
    ready_experiment_ids: Tuple[str, ...]
    metrics: ScientificCampaignMetrics
