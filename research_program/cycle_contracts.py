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


class ResearchCycleTermination(str, Enum):
    CONTINUE = "continue"
    NO_ACTIVE_CAMPAIGNS = "no_active_campaigns"
    NO_EXECUTABLE_CAMPAIGNS = "no_executable_campaigns"
    MAX_CYCLES_REACHED = "max_cycles_reached"


@dataclass(frozen=True, slots=True)
class ResearchCyclePolicy:
    max_cycles: int = 100
    stop_when_no_active: bool = True
    stop_when_no_executable: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "max_cycles",
            _positive_int("max_cycles", self.max_cycles),
        )
        object.__setattr__(
            self,
            "stop_when_no_active",
            bool(self.stop_when_no_active),
        )
        object.__setattr__(
            self,
            "stop_when_no_executable",
            bool(self.stop_when_no_executable),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "max_cycles": self.max_cycles,
            "stop_when_no_active": self.stop_when_no_active,
            "stop_when_no_executable": self.stop_when_no_executable,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l7.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class ResearchCycleRecord:
    cycle_index: int
    previous_cycle_sha256: str | None
    program_sha256: str
    portfolio_sha256: str
    schedule_sha256: str
    selection_sha256: str
    feedback_sha256: str
    revision_sha256: str
    selected_node_ids: tuple[str, ...]
    scheduled_node_ids: tuple[str, ...]
    executable_node_ids: tuple[str, ...]
    completed_node_ids: tuple[str, ...]
    termination: ResearchCycleTermination

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "cycle_index",
            _nonnegative_int("cycle_index", self.cycle_index),
        )
        if self.previous_cycle_sha256 is not None:
            object.__setattr__(
                self,
                "previous_cycle_sha256",
                _sha(
                    "previous_cycle_sha256",
                    self.previous_cycle_sha256,
                ),
            )
        for name in (
            "program_sha256",
            "portfolio_sha256",
            "schedule_sha256",
            "selection_sha256",
            "feedback_sha256",
            "revision_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )
        if not isinstance(self.termination, ResearchCycleTermination):
            raise ValidationError(
                "termination must be ResearchCycleTermination."
            )

        for name in (
            "selected_node_ids",
            "scheduled_node_ids",
            "executable_node_ids",
            "completed_node_ids",
        ):
            value = tuple(
                sorted(
                    {
                        _text(name[:-1], item)
                        for item in getattr(self, name)
                    }
                )
            )
            object.__setattr__(self, name, value)

        if not set(self.executable_node_ids).issubset(
            set(self.selected_node_ids)
        ):
            raise ValidationError(
                "executable nodes must be selected."
            )
        if not set(self.executable_node_ids).issubset(
            set(self.scheduled_node_ids)
        ):
            raise ValidationError(
                "executable nodes must be scheduled."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l7.0",
            "cycle_index": self.cycle_index,
            "previous_cycle_sha256": self.previous_cycle_sha256,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "schedule_sha256": self.schedule_sha256,
            "selection_sha256": self.selection_sha256,
            "feedback_sha256": self.feedback_sha256,
            "revision_sha256": self.revision_sha256,
            "selected_node_ids": list(self.selected_node_ids),
            "scheduled_node_ids": list(self.scheduled_node_ids),
            "executable_node_ids": list(self.executable_node_ids),
            "completed_node_ids": list(self.completed_node_ids),
            "termination": self.termination.value,
        }

    @property
    def cycle_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["cycle_sha256"] = self.cycle_sha256
        return payload


@dataclass(frozen=True, slots=True)
class AutonomousResearchCycleResult:
    cycle_id: str
    program_id: str
    program_sha256: str
    portfolio_sha256: str
    policy_sha256: str
    record: ResearchCycleRecord
    updated_signal_sha256s: tuple[tuple[str, str], ...]
    active_node_ids: tuple[str, ...]
    retired_node_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "cycle_id",
            _text("cycle_id", self.cycle_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "portfolio_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )
        if not isinstance(self.record, ResearchCycleRecord):
            raise ValidationError(
                "record must be ResearchCycleRecord."
            )

        signal_pairs = tuple(
            sorted(
                (
                    _text("signal node_id", node_id),
                    _sha("signal_sha256", digest),
                )
                for node_id, digest in self.updated_signal_sha256s
            )
        )
        if len(signal_pairs) != len({item[0] for item in signal_pairs}):
            raise ValidationError(
                "updated signal node IDs must be unique."
            )
        object.__setattr__(
            self,
            "updated_signal_sha256s",
            signal_pairs,
        )

        active = tuple(sorted(set(self.active_node_ids)))
        retired = tuple(sorted(set(self.retired_node_ids)))
        if set(active) & set(retired):
            raise ValidationError(
                "active and retired node sets must be disjoint."
            )
        object.__setattr__(self, "active_node_ids", active)
        object.__setattr__(self, "retired_node_ids", retired)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l7.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "policy_sha256": self.policy_sha256,
            "cycle_sha256": self.record.cycle_sha256,
            "updated_signal_sha256s": [
                [node_id, digest]
                for node_id, digest in self.updated_signal_sha256s
            ],
            "active_node_ids": list(self.active_node_ids),
            "retired_node_ids": list(self.retired_node_ids),
        }

    @property
    def result_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["cycle_id"] = self.cycle_id
        payload["record"] = self.record.to_dict()
        payload["result_sha256"] = self.result_sha256
        return payload
