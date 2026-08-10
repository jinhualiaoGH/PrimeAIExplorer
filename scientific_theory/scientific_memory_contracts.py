from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class ScientificMemoryState(str, Enum):
    RECORDED = "recorded"
    VALIDATED = "validated"
    RETIRED = "retired"


class MetaLearningSignalKind(str, Enum):
    INFORMATION_YIELD = "information_yield"
    RESOURCE_EFFICIENCY = "resource_efficiency"
    THEORY_IMPACT = "theory_impact"
    REPEATED_FAILURE = "repeated_failure"
    REUSABLE_PATTERN = "reusable_pattern"


class ScientificMemoryEventKind(str, Enum):
    CAMPAIGN_RECORDED = "campaign_recorded"
    MEMORY_VALIDATED = "memory_validated"
    SIGNAL_ADDED = "signal_added"
    MEMORY_RETIRED = "memory_retired"


@dataclass(frozen=True)
class ScientificMemoryPolicy:
    minimum_campaigns_for_meta_signal: int = 2
    maximum_records: int | None = None
    allow_retired_in_learning: bool = False

    def __post_init__(self) -> None:
        if self.minimum_campaigns_for_meta_signal < 1:
            raise ValueError("minimum_campaigns_for_meta_signal must be >= 1.")
        if self.maximum_records is not None and self.maximum_records < 1:
            raise ValueError("maximum_records must be >= 1.")


@dataclass(frozen=True)
class CampaignMemoryRecord:
    campaign_id: str
    campaign_sha256: str
    strategy_sha256: str
    state: ScientificMemoryState = ScientificMemoryState.RECORDED
    experiment_count: int = 0
    evidence_returned_count: int = 0
    feedback_count: int = 0
    committed_cost: float = 0.0
    theory_routes: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        for name, value in (
            ("campaign_id", self.campaign_id),
            ("campaign_sha256", self.campaign_sha256),
            ("strategy_sha256", self.strategy_sha256),
        ):
            if not value or not value.strip():
                raise ValueError(f"{name} must be non-empty.")
        if self.experiment_count < 0:
            raise ValueError("experiment_count must be >= 0.")
        if self.evidence_returned_count < 0:
            raise ValueError("evidence_returned_count must be >= 0.")
        if self.feedback_count < 0:
            raise ValueError("feedback_count must be >= 0.")
        if self.committed_cost < 0:
            raise ValueError("committed_cost must be >= 0.")
        if len(set(self.theory_routes)) != len(self.theory_routes):
            raise ValueError("theory_routes must be unique.")
        if len(set(self.tags)) != len(self.tags):
            raise ValueError("tags must be unique.")


@dataclass(frozen=True)
class MetaLearningSignal:
    signal_id: str
    kind: MetaLearningSignalKind
    campaign_ids: Tuple[str, ...]
    score: float
    rationale: str
    signal_sha256: str

    @staticmethod
    def build(
        *,
        signal_id: str,
        kind: MetaLearningSignalKind,
        campaign_ids: Tuple[str, ...],
        score: float,
        rationale: str,
    ) -> "MetaLearningSignal":
        if not signal_id or not signal_id.strip():
            raise ValueError("signal_id must be non-empty.")
        if not campaign_ids:
            raise ValueError("campaign_ids must be non-empty.")
        if len(set(campaign_ids)) != len(campaign_ids):
            raise ValueError("campaign_ids must be unique.")

        payload = {
            "signal_id": signal_id,
            "kind": kind.value,
            "campaign_ids": list(campaign_ids),
            "score": float(score),
            "rationale": rationale,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return MetaLearningSignal(
            signal_id=signal_id,
            kind=kind,
            campaign_ids=campaign_ids,
            score=float(score),
            rationale=rationale,
            signal_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificMemoryEvent:
    sequence: int
    kind: ScientificMemoryEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: ScientificMemoryEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "ScientificMemoryEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "subject_id": subject_id,
            "detail": detail,
            "parent_event_sha256": parent_event_sha256,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return ScientificMemoryEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificMemorySnapshot:
    campaigns: Tuple[CampaignMemoryRecord, ...] = ()
    signals: Tuple[MetaLearningSignal, ...] = ()
    events: Tuple[ScientificMemoryEvent, ...] = ()
    memory_sha256: str = ""

    def campaign_map(self) -> Mapping[str, CampaignMemoryRecord]:
        return {record.campaign_id: record for record in self.campaigns}

    def signal_map(self) -> Mapping[str, MetaLearningSignal]:
        return {signal.signal_id: signal for signal in self.signals}


@dataclass(frozen=True)
class ScientificMemoryMetrics:
    campaign_count: int
    validated_campaign_count: int
    retired_campaign_count: int
    total_experiments: int
    total_evidence_returns: int
    total_feedback_routes: int
    total_committed_cost: float
    signal_count: int
    mean_information_yield: float | None


@dataclass(frozen=True)
class MetaStrategyRecommendation:
    basis_campaign_ids: Tuple[str, ...]
    preferred_tags: Tuple[str, ...]
    avoid_tags: Tuple[str, ...]
    preferred_routes: Tuple[str, ...]
    rationale: str
    recommendation_sha256: str
