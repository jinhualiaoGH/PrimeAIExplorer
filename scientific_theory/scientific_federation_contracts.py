from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class FederationState(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


class InstitutionMembershipState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    PAUSED = "paused"
    DEFERRED = "deferred"
    RETIRED = "retired"


class FederationEventKind(str, Enum):
    REGISTERED = "registered"
    STARTED = "started"
    PORTFOLIO_ADAPTED = "portfolio_adapted"
    MEMBERSHIP_CHANGED = "membership_changed"
    PAUSED = "paused"
    RESUMED = "resumed"
    COMPLETED = "completed"
    STOPPED = "stopped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class FederationPolicy:
    minimum_active_institutions: int = 1
    maximum_active_institutions: int | None = None
    maximum_total_allocation: float | None = None

    strategic_alignment_weight: float = 1.0
    federation_diversity_weight: float = 1.0
    evidence_maturity_weight: float = 1.0
    coordination_value_weight: float = 1.0
    resilience_weight: float = 1.0
    cost_weight: float = 0.0

    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.minimum_active_institutions < 0:
            raise ValueError("minimum_active_institutions must be >= 0.")

        if (
            self.maximum_active_institutions is not None
            and self.maximum_active_institutions
            < self.minimum_active_institutions
        ):
            raise ValueError(
                "maximum_active_institutions must be >= "
                "minimum_active_institutions."
            )

        if (
            self.maximum_total_allocation is not None
            and self.maximum_total_allocation < 0
        ):
            raise ValueError("maximum_total_allocation must be >= 0.")

        for name, value in (
            ("strategic_alignment_weight", self.strategic_alignment_weight),
            ("federation_diversity_weight", self.federation_diversity_weight),
            ("evidence_maturity_weight", self.evidence_maturity_weight),
            ("coordination_value_weight", self.coordination_value_weight),
            ("resilience_weight", self.resilience_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")


@dataclass(frozen=True)
class FederatedInstitution:
    institution_id: str
    objective: str
    strategy_sha256: str

    state: InstitutionMembershipState = InstitutionMembershipState.PROPOSED

    strategic_alignment: float = 0.0
    diversity_value: float = 0.0
    evidence_maturity: float = 0.0
    coordination_value: float = 0.0
    resilience_value: float = 0.0
    estimated_allocation: float = 0.0

    federation_score: float | None = None

    domains: Tuple[str, ...] = ()
    complementary_institution_ids: Tuple[str, ...] = ()
    conflicting_institution_ids: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.institution_id or not self.institution_id.strip():
            raise ValueError("institution_id must be non-empty.")

        if not self.objective or not self.objective.strip():
            raise ValueError("objective must be non-empty.")

        if not self.strategy_sha256 or not self.strategy_sha256.strip():
            raise ValueError("strategy_sha256 must be non-empty.")

        for name, value in (
            ("strategic_alignment", self.strategic_alignment),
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

        if len(set(self.complementary_institution_ids)) != len(
            self.complementary_institution_ids
        ):
            raise ValueError(
                "complementary_institution_ids must be unique."
            )

        if len(set(self.conflicting_institution_ids)) != len(
            self.conflicting_institution_ids
        ):
            raise ValueError(
                "conflicting_institution_ids must be unique."
            )

        if self.institution_id in self.complementary_institution_ids:
            raise ValueError("institution cannot complement itself.")

        if self.institution_id in self.conflicting_institution_ids:
            raise ValueError("institution cannot conflict with itself.")

        if set(self.complementary_institution_ids) & set(
            self.conflicting_institution_ids
        ):
            raise ValueError(
                "institution cannot be both complementary and conflicting."
            )


@dataclass(frozen=True)
class FederationEvent:
    sequence: int
    kind: FederationEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: FederationEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "FederationEvent":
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

        return FederationEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ScientificFederationRecord:
    federation_id: str
    institution_memory_sha256: str
    state: FederationState
    institutions: Tuple[FederatedInstitution, ...]
    events: Tuple[FederationEvent, ...] = ()
    federation_sha256: str = ""

    def institution_map(self) -> Mapping[str, FederatedInstitution]:
        return {
            institution.institution_id: institution
            for institution in self.institutions
        }


@dataclass(frozen=True)
class FederationMetrics:
    institution_count: int
    active_count: int
    paused_count: int
    deferred_count: int
    retired_count: int
    active_total_allocation: float
    active_domain_count: int
    mean_active_federation_score: float | None


@dataclass(frozen=True)
class FederationAdaptationResult:
    federation: ScientificFederationRecord
    active_institution_ids: Tuple[str, ...]
    deferred_institution_ids: Tuple[str, ...]
    metrics: FederationMetrics
