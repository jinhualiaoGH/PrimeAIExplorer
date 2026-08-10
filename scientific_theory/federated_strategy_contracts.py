from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class FederatedStrategyState(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ADAPTING = "adapting"
    PAUSED = "paused"
    SUPERSEDED = "superseded"
    RETIRED = "retired"


class FederatedObjectiveState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    DEFERRED = "deferred"
    COMPLETED = "completed"
    RETIRED = "retired"


class FederatedAdaptationKind(str, Enum):
    CONTINUE = "continue"
    REBALANCE = "rebalance"
    EXPAND = "expand"
    CONTRACT = "contract"
    PAUSE = "pause"
    RETIRE = "retire"


class FederatedStrategyEventKind(str, Enum):
    REGISTERED = "registered"
    ACTIVATED = "activated"
    OBJECTIVES_ADAPTED = "objectives_adapted"
    ADAPTATION_PROPOSED = "adaptation_proposed"
    ADAPTATION_APPLIED = "adaptation_applied"
    PAUSED = "paused"
    RESUMED = "resumed"
    SUPERSEDED = "superseded"
    RETIRED = "retired"


@dataclass(frozen=True)
class FederatedStrategyPolicy:
    minimum_active_objectives: int = 1
    maximum_active_objectives: int | None = None
    maximum_total_allocation: float | None = None

    evidence_weight: float = 1.0
    federation_alignment_weight: float = 1.0
    cross_institution_diversity_weight: float = 1.0
    resilience_weight: float = 1.0
    coordination_weight: float = 1.0
    cost_weight: float = 0.0

    minimum_supporting_institutions_for_change: int = 2
    allow_pause_resume: bool = True

    def __post_init__(self) -> None:
        if self.minimum_active_objectives < 0:
            raise ValueError("minimum_active_objectives must be >= 0.")

        if (
            self.maximum_active_objectives is not None
            and self.maximum_active_objectives < self.minimum_active_objectives
        ):
            raise ValueError(
                "maximum_active_objectives must be >= minimum_active_objectives."
            )

        if (
            self.maximum_total_allocation is not None
            and self.maximum_total_allocation < 0
        ):
            raise ValueError("maximum_total_allocation must be >= 0.")

        if self.minimum_supporting_institutions_for_change < 1:
            raise ValueError(
                "minimum_supporting_institutions_for_change must be >= 1."
            )

        for name, value in (
            ("evidence_weight", self.evidence_weight),
            ("federation_alignment_weight", self.federation_alignment_weight),
            (
                "cross_institution_diversity_weight",
                self.cross_institution_diversity_weight,
            ),
            ("resilience_weight", self.resilience_weight),
            ("coordination_weight", self.coordination_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")


@dataclass(frozen=True)
class FederatedStrategicObjective:
    objective_id: str
    description: str
    state: FederatedObjectiveState = FederatedObjectiveState.PROPOSED

    evidence_support: float = 0.0
    federation_alignment: float = 0.0
    cross_institution_diversity: float = 0.0
    resilience_value: float = 0.0
    coordination_value: float = 0.0
    estimated_allocation: float = 0.0

    objective_score: float | None = None

    supporting_institution_ids: Tuple[str, ...] = ()
    preferred_domains: Tuple[str, ...] = ()
    avoid_domains: Tuple[str, ...] = ()
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.objective_id or not self.objective_id.strip():
            raise ValueError("objective_id must be non-empty.")

        if not self.description or not self.description.strip():
            raise ValueError("description must be non-empty.")

        for name, value in (
            ("evidence_support", self.evidence_support),
            ("federation_alignment", self.federation_alignment),
            (
                "cross_institution_diversity",
                self.cross_institution_diversity,
            ),
            ("resilience_value", self.resilience_value),
            ("coordination_value", self.coordination_value),
            ("estimated_allocation", self.estimated_allocation),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        if len(set(self.supporting_institution_ids)) != len(
            self.supporting_institution_ids
        ):
            raise ValueError("supporting_institution_ids must be unique.")

        if len(set(self.preferred_domains)) != len(self.preferred_domains):
            raise ValueError("preferred_domains must be unique.")

        if len(set(self.avoid_domains)) != len(self.avoid_domains):
            raise ValueError("avoid_domains must be unique.")

        if set(self.preferred_domains) & set(self.avoid_domains):
            raise ValueError(
                "preferred_domains and avoid_domains must be disjoint."
            )


@dataclass(frozen=True)
class FederatedAdaptationProposal:
    proposal_id: str
    kind: FederatedAdaptationKind
    rationale: str
    supporting_institution_ids: Tuple[str, ...]
    target_objective_ids: Tuple[str, ...] = ()
    proposed_allocation_delta: float = 0.0
    proposal_sha256: str = ""

    @staticmethod
    def build(
        *,
        proposal_id: str,
        kind: FederatedAdaptationKind,
        rationale: str,
        supporting_institution_ids: Tuple[str, ...],
        target_objective_ids: Tuple[str, ...] = (),
        proposed_allocation_delta: float = 0.0,
    ) -> "FederatedAdaptationProposal":
        if not proposal_id or not proposal_id.strip():
            raise ValueError("proposal_id must be non-empty.")

        if not rationale or not rationale.strip():
            raise ValueError("rationale must be non-empty.")

        if len(set(supporting_institution_ids)) != len(
            supporting_institution_ids
        ):
            raise ValueError(
                "supporting_institution_ids must be unique."
            )

        if len(set(target_objective_ids)) != len(target_objective_ids):
            raise ValueError("target_objective_ids must be unique.")

        payload = {
            "proposal_id": proposal_id,
            "kind": kind.value,
            "rationale": rationale,
            "supporting_institution_ids": list(supporting_institution_ids),
            "target_objective_ids": list(target_objective_ids),
            "proposed_allocation_delta": proposed_allocation_delta,
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return FederatedAdaptationProposal(
            proposal_id=proposal_id,
            kind=kind,
            rationale=rationale,
            supporting_institution_ids=supporting_institution_ids,
            target_objective_ids=target_objective_ids,
            proposed_allocation_delta=proposed_allocation_delta,
            proposal_sha256=digest,
        )


@dataclass(frozen=True)
class FederatedStrategyEvent:
    sequence: int
    kind: FederatedStrategyEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: FederatedStrategyEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "FederatedStrategyEvent":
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

        return FederatedStrategyEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class FederatedStrategyRecord:
    strategy_id: str
    federation_sha256: str
    state: FederatedStrategyState
    objectives: Tuple[FederatedStrategicObjective, ...]
    proposals: Tuple[FederatedAdaptationProposal, ...] = ()
    events: Tuple[FederatedStrategyEvent, ...] = ()
    strategy_sha256: str = ""

    def objective_map(self) -> Mapping[str, FederatedStrategicObjective]:
        return {
            objective.objective_id: objective
            for objective in self.objectives
        }

    def proposal_map(self) -> Mapping[str, FederatedAdaptationProposal]:
        return {
            proposal.proposal_id: proposal
            for proposal in self.proposals
        }


@dataclass(frozen=True)
class FederatedStrategyMetrics:
    objective_count: int
    active_count: int
    deferred_count: int
    completed_count: int
    retired_count: int
    active_total_allocation: float
    active_domain_count: int
    mean_active_objective_score: float | None
    proposal_count: int


@dataclass(frozen=True)
class FederatedObjectiveAdaptationResult:
    strategy: FederatedStrategyRecord
    active_objective_ids: Tuple[str, ...]
    deferred_objective_ids: Tuple[str, ...]
    metrics: FederatedStrategyMetrics
