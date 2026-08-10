from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class ExperimentProposalState(str, Enum):
    PROPOSED = "proposed"
    ELIGIBLE = "eligible"
    SELECTED = "selected"
    DEFERRED = "deferred"
    REJECTED = "rejected"


class ExperimentStrategyEventKind(str, Enum):
    REGISTERED = "registered"
    ASSESSED = "assessed"
    STATE_CHANGED = "state_changed"
    SELECTION_APPLIED = "selection_applied"


@dataclass(frozen=True)
class ExperimentStrategyPolicy:
    information_weight: float = 1.0
    discrimination_weight: float = 1.0
    cost_weight: float = 0.0
    minimum_selected: int = 1
    maximum_selected: int | None = None
    maximum_total_cost: float | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("information_weight", self.information_weight),
            ("discrimination_weight", self.discrimination_weight),
            ("cost_weight", self.cost_weight),
        ):
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        if self.minimum_selected < 0:
            raise ValueError("minimum_selected must be >= 0.")

        if (
            self.maximum_selected is not None
            and self.maximum_selected < self.minimum_selected
        ):
            raise ValueError(
                "maximum_selected must be >= minimum_selected."
            )

        if (
            self.maximum_total_cost is not None
            and self.maximum_total_cost < 0
        ):
            raise ValueError("maximum_total_cost must be >= 0.")


@dataclass(frozen=True)
class ExperimentProposal:
    experiment_id: str
    objective: str
    theory_ids: Tuple[str, ...]
    state: ExperimentProposalState = ExperimentProposalState.PROPOSED
    expected_information_gain: float | None = None
    discrimination_score: float | None = None
    estimated_cost: float | None = None
    utility_score: float | None = None
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.experiment_id or not self.experiment_id.strip():
            raise ValueError("experiment_id must be non-empty.")
        if not self.objective or not self.objective.strip():
            raise ValueError("objective must be non-empty.")
        if len(self.theory_ids) < 2:
            raise ValueError(
                "a discriminative experiment must target at least two theories."
            )
        if len(set(self.theory_ids)) != len(self.theory_ids):
            raise ValueError("theory_ids must be unique.")


@dataclass(frozen=True)
class ExperimentStrategyEvent:
    sequence: int
    kind: ExperimentStrategyEventKind
    experiment_id: str | None
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: ExperimentStrategyEventKind,
        experiment_id: str | None,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "ExperimentStrategyEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "experiment_id": experiment_id,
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
        return ExperimentStrategyEvent(
            sequence=sequence,
            kind=kind,
            experiment_id=experiment_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class ExperimentStrategySnapshot:
    proposals: Tuple[ExperimentProposal, ...] = ()
    events: Tuple[ExperimentStrategyEvent, ...] = ()
    strategy_sha256: str = ""

    def proposal_map(self) -> Mapping[str, ExperimentProposal]:
        return {
            proposal.experiment_id: proposal
            for proposal in self.proposals
        }


@dataclass(frozen=True)
class ExperimentStrategyMetrics:
    proposal_count: int
    proposed_count: int
    eligible_count: int
    selected_count: int
    deferred_count: int
    rejected_count: int
    assessed_count: int
    selected_total_cost: float
    selected_mean_utility: float | None
    theory_coverage_count: int


@dataclass(frozen=True)
class ExperimentSelectionResult:
    strategy: ExperimentStrategySnapshot
    selected_experiment_ids: Tuple[str, ...]
    deferred_experiment_ids: Tuple[str, ...]
    metrics: ExperimentStrategyMetrics
