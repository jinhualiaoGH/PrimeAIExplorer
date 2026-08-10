from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from hashlib import sha256
import json
from typing import Mapping, Tuple


class TheoryPopulationState(str, Enum):
    ACTIVE = "active"
    CHALLENGED = "challenged"
    DORMANT = "dormant"
    SUPERSEDED = "superseded"
    REJECTED = "rejected"


class TheoryPortfolioEventKind(str, Enum):
    REGISTERED = "registered"
    SCORED = "scored"
    STATE_CHANGED = "state_changed"
    SELECTION_APPLIED = "selection_applied"
    SUCCESSOR_LINKED = "successor_linked"


@dataclass(frozen=True)
class TheoryPortfolioPolicy:
    minimum_active_population: int = 1
    maximum_active_population: int | None = None
    preserve_challengers: bool = True
    allow_reactivation: bool = True
    allow_rejected_reactivation: bool = False

    def __post_init__(self) -> None:
        if self.minimum_active_population < 0:
            raise ValueError("minimum_active_population must be >= 0.")
        if (
            self.maximum_active_population is not None
            and self.maximum_active_population < self.minimum_active_population
        ):
            raise ValueError(
                "maximum_active_population must be >= minimum_active_population."
            )


@dataclass(frozen=True)
class TheoryPortfolioMember:
    theory_id: str
    generation: int = 1
    state: TheoryPopulationState = TheoryPopulationState.ACTIVE
    score: float | None = None
    predecessor_theory_id: str | None = None
    successor_theory_id: str | None = None
    family_id: str | None = None
    metadata: Tuple[Tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not self.theory_id or not self.theory_id.strip():
            raise ValueError("theory_id must be non-empty.")
        if self.generation < 1:
            raise ValueError("generation must be >= 1.")


@dataclass(frozen=True)
class TheoryPortfolioEvent:
    sequence: int
    kind: TheoryPortfolioEventKind
    theory_id: str | None
    detail: str
    parent_event_sha256: str | None
    event_sha256: str

    @staticmethod
    def build(
        *,
        sequence: int,
        kind: TheoryPortfolioEventKind,
        theory_id: str | None,
        detail: str,
        parent_event_sha256: str | None,
    ) -> "TheoryPortfolioEvent":
        payload = {
            "sequence": sequence,
            "kind": kind.value,
            "theory_id": theory_id,
            "detail": detail,
            "parent_event_sha256": parent_event_sha256,
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return TheoryPortfolioEvent(
            sequence=sequence,
            kind=kind,
            theory_id=theory_id,
            detail=detail,
            parent_event_sha256=parent_event_sha256,
            event_sha256=digest,
        )


@dataclass(frozen=True)
class TheoryPortfolioSnapshot:
    members: Tuple[TheoryPortfolioMember, ...] = ()
    events: Tuple[TheoryPortfolioEvent, ...] = ()
    portfolio_sha256: str = ""

    def member_map(self) -> Mapping[str, TheoryPortfolioMember]:
        return {member.theory_id: member for member in self.members}


@dataclass(frozen=True)
class TheoryPortfolioMetrics:
    population_size: int
    active_population: int
    challenged_population: int
    dormant_population: int
    terminal_population: int
    scored_population: int
    score_mean: float | None
    score_spread: float | None
    family_count: int
    lineage_edge_count: int


@dataclass(frozen=True)
class TheoryPortfolioSelectionResult:
    portfolio: TheoryPortfolioSnapshot
    retained_theory_ids: Tuple[str, ...]
    challenged_theory_ids: Tuple[str, ...]
    dormant_theory_ids: Tuple[str, ...]
    metrics: TheoryPortfolioMetrics
