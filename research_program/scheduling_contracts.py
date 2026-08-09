from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(
        char not in "0123456789abcdef"
        for char in value
    ):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _nonnegative_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(
            f"{name} must be a non-negative integer."
        )
    return value


def _positive_int(name: str, value: int) -> int:
    value = _nonnegative_int(name, value)
    if value == 0:
        raise ValidationError(f"{name} must be positive.")
    return value


def _nonnegative_float(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value < 0.0:
        raise ValidationError(f"{name} must be non-negative.")
    return value


class ScheduleDecision(str, Enum):
    SCHEDULED = "scheduled"
    DEFERRED_BUDGET = "deferred_budget"
    DEFERRED_CONCURRENCY = "deferred_concurrency"
    BLOCKED_DEPENDENCY = "blocked_dependency"


@dataclass(frozen=True, slots=True)
class CampaignCostEstimate:
    node_id: str
    run_count: int
    cost_units: float = 0.0
    wall_clock_minutes: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "node_id",
            _text("node_id", self.node_id),
        )
        object.__setattr__(
            self,
            "run_count",
            _positive_int("run_count", self.run_count),
        )
        object.__setattr__(
            self,
            "cost_units",
            _nonnegative_float("cost_units", self.cost_units),
        )
        object.__setattr__(
            self,
            "wall_clock_minutes",
            _nonnegative_int(
                "wall_clock_minutes",
                self.wall_clock_minutes,
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "run_count": self.run_count,
            "cost_units": self.cost_units,
            "wall_clock_minutes": self.wall_clock_minutes,
        }


@dataclass(frozen=True, slots=True)
class PortfolioSchedulingBudget:
    max_total_runs: int
    max_parallel_campaigns: int = 1
    max_cost_units: float | None = None
    max_wall_clock_minutes: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "max_total_runs",
            _positive_int(
                "max_total_runs",
                self.max_total_runs,
            ),
        )
        object.__setattr__(
            self,
            "max_parallel_campaigns",
            _positive_int(
                "max_parallel_campaigns",
                self.max_parallel_campaigns,
            ),
        )

        if self.max_cost_units is not None:
            object.__setattr__(
                self,
                "max_cost_units",
                _nonnegative_float(
                    "max_cost_units",
                    self.max_cost_units,
                ),
            )

        if self.max_wall_clock_minutes is not None:
            object.__setattr__(
                self,
                "max_wall_clock_minutes",
                _positive_int(
                    "max_wall_clock_minutes",
                    self.max_wall_clock_minutes,
                ),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_total_runs": self.max_total_runs,
            "max_parallel_campaigns":
                self.max_parallel_campaigns,
            "max_cost_units": self.max_cost_units,
            "max_wall_clock_minutes":
                self.max_wall_clock_minutes,
        }


@dataclass(frozen=True, slots=True)
class PortfolioScheduleEntry:
    sequence: int
    node_id: str
    wave_index: int
    decision: ScheduleDecision
    run_count: int
    cost_units: float
    wall_clock_minutes: int
    reason: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "sequence",
            _nonnegative_int("sequence", self.sequence),
        )
        object.__setattr__(
            self,
            "node_id",
            _text("node_id", self.node_id),
        )
        object.__setattr__(
            self,
            "wave_index",
            _nonnegative_int("wave_index", self.wave_index),
        )
        if not isinstance(self.decision, ScheduleDecision):
            raise ValidationError(
                "decision must be ScheduleDecision."
            )
        object.__setattr__(
            self,
            "run_count",
            _positive_int("run_count", self.run_count),
        )
        object.__setattr__(
            self,
            "cost_units",
            _nonnegative_float("cost_units", self.cost_units),
        )
        object.__setattr__(
            self,
            "wall_clock_minutes",
            _nonnegative_int(
                "wall_clock_minutes",
                self.wall_clock_minutes,
            ),
        )
        if self.reason:
            object.__setattr__(
                self,
                "reason",
                self.reason.strip(),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "sequence": self.sequence,
            "node_id": self.node_id,
            "wave_index": self.wave_index,
            "decision": self.decision.value,
            "run_count": self.run_count,
            "cost_units": self.cost_units,
            "wall_clock_minutes": self.wall_clock_minutes,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class PortfolioSchedule:
    schedule_id: str
    program_id: str
    program_sha256: str
    portfolio_sha256: str
    entries: tuple[PortfolioScheduleEntry, ...]
    max_parallel_campaigns: int
    run_budget: int
    cost_budget: float | None
    wall_clock_budget_minutes: int | None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "schedule_id",
            _text("schedule_id", self.schedule_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        object.__setattr__(
            self,
            "program_sha256",
            _sha("program_sha256", self.program_sha256),
        )
        object.__setattr__(
            self,
            "portfolio_sha256",
            _sha("portfolio_sha256", self.portfolio_sha256),
        )
        object.__setattr__(
            self,
            "max_parallel_campaigns",
            _positive_int(
                "max_parallel_campaigns",
                self.max_parallel_campaigns,
            ),
        )
        object.__setattr__(
            self,
            "run_budget",
            _positive_int("run_budget", self.run_budget),
        )
        if self.cost_budget is not None:
            object.__setattr__(
                self,
                "cost_budget",
                _nonnegative_float(
                    "cost_budget",
                    self.cost_budget,
                ),
            )
        if self.wall_clock_budget_minutes is not None:
            object.__setattr__(
                self,
                "wall_clock_budget_minutes",
                _positive_int(
                    "wall_clock_budget_minutes",
                    self.wall_clock_budget_minutes,
                ),
            )

        entries = tuple(
            sorted(
                self.entries,
                key=lambda item: (
                    item.sequence,
                    item.node_id,
                ),
            )
        )

        node_ids = [
            item.node_id
            for item in entries
        ]

        if len(node_ids) != len(set(node_ids)):
            raise ValidationError(
                "schedule entries must contain unique node IDs."
            )

        object.__setattr__(
            self,
            "entries",
            entries,
        )

    @property
    def scheduled_entries(self) -> tuple[PortfolioScheduleEntry, ...]:
        return tuple(
            item
            for item in self.entries
            if item.decision is ScheduleDecision.SCHEDULED
        )

    @property
    def deferred_entries(self) -> tuple[PortfolioScheduleEntry, ...]:
        return tuple(
            item
            for item in self.entries
            if item.decision is not ScheduleDecision.SCHEDULED
        )

    @property
    def scheduled_runs(self) -> int:
        return sum(
            item.run_count
            for item in self.scheduled_entries
        )

    @property
    def scheduled_cost_units(self) -> float:
        return sum(
            item.cost_units
            for item in self.scheduled_entries
        )

    @property
    def scheduled_wall_clock_minutes(self) -> int:
        return sum(
            item.wall_clock_minutes
            for item in self.scheduled_entries
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l3.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "entries": [
                item.to_dict()
                for item in self.entries
            ],
            "max_parallel_campaigns": self.max_parallel_campaigns,
            "run_budget": self.run_budget,
            "cost_budget": self.cost_budget,
            "wall_clock_budget_minutes": (
                self.wall_clock_budget_minutes
            ),
        }

    @property
    def schedule_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["schedule_id"] = self.schedule_id
        payload["scheduled_runs"] = self.scheduled_runs
        payload["scheduled_cost_units"] = self.scheduled_cost_units
        payload["scheduled_wall_clock_minutes"] = (
            self.scheduled_wall_clock_minutes
        )
        payload["schedule_sha256"] = self.schedule_sha256
        return payload
