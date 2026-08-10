from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class GlobalPortfolioState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


class FederationPortfolioState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    PAUSED = "paused"
    DEFERRED = "deferred"
    RETIRED = "retired"


class GlobalPortfolioEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    PORTFOLIO_ADAPTED = "portfolio_adapted"
    FEDERATION_STATE_CHANGED = "federation_state_changed"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class GlobalPortfolioPolicy:
    minimum_active_federations: int = 1
    maximum_active_federations: int | None = None
    maximum_total_allocation: float | None = None

    global_alignment_weight: float = 1.0
    federation_diversity_weight: float = 1.0
    evidence_maturity_weight: float = 1.0
    coordination_value_weight: float = 1.0
    resilience_weight: float = 1.0
    cost_weight: float = 0.0

    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.minimum_active_federations < 0:
            raise ValueError("minimum_active_federations must be >= 0.")

        if (
            self.maximum_active_federations is not None
            and self.maximum_active_federations
            < self.minimum_active_federations
        ):
            raise ValueError(
                "maximum_active_federations must be >= "
                "minimum_active_federations."
            )

        if (
            self.maximum_total_allocation is not None
            and self.maximum_total_allocation < 0
        ):
            raise ValueError("maximum_total_allocation must be >= 0.")

        for name, value in (
            ("global_alignment_weight", self.global_alignment_weight),
            ("federation_diversity_weight", self.federation_diversity_weight),
            ("evidence_maturity_weight", self.evidence_maturity_weight),
            ("coordination_value_weight", self.coordination_value_weight),
            ("resilience_weight", self.resilience_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")


@dataclass(frozen=True)
class ScientificFederationPortfolioEntry:
    federation_id: str
    objective: str
    strategy_sha256: str

    state: FederationPortfolioState = FederationPortfolioState.PROPOSED

    global_alignment: float = 0.0
    diversity_value: float = 0.0
    evidence_maturity: float = 0.0
    coordination_value: float = 0.0
    resilience_value: float = 0.0
    estimated_allocation: float = 0.0

    global_score: float | None = None

    domains: Tuple[str, ...] = ()
    complementary_federation_ids: Tuple[str, ...] = ()
    conflicting_federation_ids: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.federation_id or not self.federation_id.strip():
            raise ValueError("federation_id must be non-empty.")

        if not self.objective or not self.objective.strip():
            raise ValueError("objective must be non-empty.")

        if not self.strategy_sha256 or not self.strategy_sha256.strip():
            raise ValueError("strategy_sha256 must be non-empty.")

        for name, value in (
            ("global_alignment", self.global_alignment),
            ("diversity_value", self.diversity_value),
            ("evidence_maturity", self.evidence_maturity),
            ("coordination_value", self.coordination_value),
            ("resilience_value", self.resilience_value),
            ("estimated_allocation", self.estimated_allocation),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        if len(set(self.domains)) != len(self.domains):
            raise ValueError("domains must be unique.")

        if len(set(self.complementary_federation_ids)) != len(
            self.complementary_federation_ids
        ):
            raise ValueError(
                "complementary_federation_ids must be unique."
            )

        if len(set(self.conflicting_federation_ids)) != len(
            self.conflicting_federation_ids
        ):
            raise ValueError(
                "conflicting_federation_ids must be unique."
            )

        if self.federation_id in self.complementary_federation_ids:
            raise ValueError("federation cannot complement itself.")

        if self.federation_id in self.conflicting_federation_ids:
            raise ValueError("federation cannot conflict with itself.")

        if set(self.complementary_federation_ids) & set(
            self.conflicting_federation_ids
        ):
            raise ValueError(
                "federation cannot be both complementary and conflicting."
            )


@dataclass(frozen=True)
class GlobalPortfolioEvent:
    sequence: int
    kind: GlobalPortfolioEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: GlobalPortfolioEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "GlobalPortfolioEvent":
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

        return GlobalPortfolioEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class GlobalResearchPortfolioRecord:
    portfolio_id: str
    federation_memory_sha256: str
    state: GlobalPortfolioState
    federations: Tuple[ScientificFederationPortfolioEntry, ...]
    events: Tuple[GlobalPortfolioEvent, ...] = ()
    portfolio_sha256: str = ""

    def federation_map(self) -> Mapping[str, ScientificFederationPortfolioEntry]:
        return {
            federation.federation_id: federation
            for federation in self.federations
        }


@dataclass(frozen=True)
class GlobalPortfolioMetrics:
    federation_count: int
    active_count: int
    paused_count: int
    deferred_count: int
    retired_count: int
    active_total_allocation: float
    active_domain_count: int
    mean_active_global_score: float | None


@dataclass(frozen=True)
class GlobalPortfolioAdaptationResult:
    portfolio: GlobalResearchPortfolioRecord
    active_federation_ids: Tuple[str, ...]
    deferred_federation_ids: Tuple[str, ...]
    metrics: GlobalPortfolioMetrics
