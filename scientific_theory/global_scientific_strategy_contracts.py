from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class GlobalStrategyState(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    ADAPTING = "adapting"
    PAUSED = "paused"
    SUPERSEDED = "superseded"
    RETIRED = "retired"


class EcosystemObjectiveState(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    DEFERRED = "deferred"
    COMPLETED = "completed"
    RETIRED = "retired"


class EcosystemAdaptationKind(str, Enum):
    CONTINUE = "continue"
    REBALANCE = "rebalance"
    EXPAND = "expand"
    CONTRACT = "contract"
    DIVERSIFY = "diversify"
    CONSOLIDATE = "consolidate"
    PAUSE = "pause"
    RETIRE = "retire"


class GlobalStrategyEventKind(str, Enum):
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
class GlobalStrategyPolicy:
    minimum_active_objectives: int = 1
    maximum_active_objectives: int | None = None
    maximum_total_allocation: float | None = None

    evidence_weight: float = 1.0
    global_alignment_weight: float = 1.0
    ecosystem_diversity_weight: float = 1.0
    resilience_weight: float = 1.0
    coordination_weight: float = 1.0
    learning_value_weight: float = 1.0
    cost_weight: float = 0.0

    minimum_supporting_federations_for_change: int = 2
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

        if self.minimum_supporting_federations_for_change < 1:
            raise ValueError(
                "minimum_supporting_federations_for_change must be >= 1."
            )

        for name, value in (
            ("evidence_weight", self.evidence_weight),
            ("global_alignment_weight", self.global_alignment_weight),
            ("ecosystem_diversity_weight", self.ecosystem_diversity_weight),
            ("resilience_weight", self.resilience_weight),
            ("coordination_weight", self.coordination_weight),
            ("learning_value_weight", self.learning_value_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")


@dataclass(frozen=True)
class EcosystemStrategicObjective:
    objective_id: str
    description: str
    state: EcosystemObjectiveState = EcosystemObjectiveState.PROPOSED

    evidence_support: float = 0.0
    global_alignment: float = 0.0
    ecosystem_diversity: float = 0.0
    resilience_value: float = 0.0
    coordination_value: float = 0.0
    learning_value: float = 0.0
    estimated_allocation: float = 0.0

    objective_score: float | None = None

    supporting_federation_ids: Tuple[str, ...] = ()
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
            ("global_alignment", self.global_alignment),
            ("ecosystem_diversity", self.ecosystem_diversity),
            ("resilience_value", self.resilience_value),
            ("coordination_value", self.coordination_value),
            ("learning_value", self.learning_value),
            ("estimated_allocation", self.estimated_allocation),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        if len(set(self.supporting_federation_ids)) != len(
            self.supporting_federation_ids
        ):
            raise ValueError("supporting_federation_ids must be unique.")

        if len(set(self.preferred_domains)) != len(self.preferred_domains):
            raise ValueError("preferred_domains must be unique.")

        if len(set(self.avoid_domains)) != len(self.avoid_domains):
            raise ValueError("avoid_domains must be unique.")

        if set(self.preferred_domains) & set(self.avoid_domains):
            raise ValueError(
                "preferred_domains and avoid_domains must be disjoint."
            )


@dataclass(frozen=True)
class EcosystemAdaptationProposal:
    proposal_id: str
    kind: EcosystemAdaptationKind
    rationale: str
    supporting_federation_ids: Tuple[str, ...]
    target_objective_ids: Tuple[str, ...] = ()
    proposed_allocation_delta: float = 0.0
    proposal_sha256: str = ""

    @staticmethod
    def build(
        *,
        proposal_id: str,
        kind: EcosystemAdaptationKind,
        rationale: str,
        supporting_federation_ids: Tuple[str, ...],
        target_objective_ids: Tuple[str, ...] = (),
        proposed_allocation_delta: float = 0.0,
    ) -> "EcosystemAdaptationProposal":
        if not proposal_id or not proposal_id.strip():
            raise ValueError("proposal_id must be non-empty.")

        if not rationale or not rationale.strip():
            raise ValueError("rationale must be non-empty.")

        if len(set(supporting_federation_ids)) != len(
            supporting_federation_ids
        ):
            raise ValueError("supporting_federation_ids must be unique.")

        if len(set(target_objective_ids)) != len(target_objective_ids):
            raise ValueError("target_objective_ids must be unique.")

        payload = {
            "proposal_id": proposal_id,
            "kind": kind.value,
            "rationale": rationale,
            "supporting_federation_ids": list(supporting_federation_ids),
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

        return EcosystemAdaptationProposal(
            proposal_id=proposal_id,
            kind=kind,
            rationale=rationale,
            supporting_federation_ids=supporting_federation_ids,
            target_objective_ids=target_objective_ids,
            proposed_allocation_delta=proposed_allocation_delta,
            proposal_sha256=digest,
        )


@dataclass(frozen=True)
class GlobalStrategyEvent:
    sequence: int
    kind: GlobalStrategyEventKind
    subject_id: str
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: GlobalStrategyEventKind,
        subject_id: str,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "GlobalStrategyEvent":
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

        return GlobalStrategyEvent(
            sequence=sequence,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class GlobalScientificStrategyRecord:
    strategy_id: str
    global_portfolio_sha256: str
    state: GlobalStrategyState
    objectives: Tuple[EcosystemStrategicObjective, ...]
    proposals: Tuple[EcosystemAdaptationProposal, ...] = ()
    events: Tuple[GlobalStrategyEvent, ...] = ()
    strategy_sha256: str = ""

    def objective_map(self) -> Mapping[str, EcosystemStrategicObjective]:
        return {
            objective.objective_id: objective
            for objective in self.objectives
        }

    def proposal_map(self) -> Mapping[str, EcosystemAdaptationProposal]:
        return {
            proposal.proposal_id: proposal
            for proposal in self.proposals
        }


@dataclass(frozen=True)
class GlobalStrategyMetrics:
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
class EcosystemObjectiveAdaptationResult:
    strategy: GlobalScientificStrategyRecord
    active_objective_ids: Tuple[str, ...]
    deferred_objective_ids: Tuple[str, ...]
    metrics: GlobalStrategyMetrics
