from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _nonnegative_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValidationError(f"{name} must be a non-negative integer.")
    return value


def _finite_nonnegative(name: str, value: float | int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValidationError(f"{name} must be finite.")
    if value < 0:
        raise ValidationError(f"{name} cannot be negative.")
    return value


class ExecutionStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


class AttemptStatus(str, Enum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class ExecutionRequest:
    node_id: str
    run_id: str
    campaign_sha256: str
    input_id: str
    target_id: str
    provider_id: str | None
    model_id: str | None
    runtime_id: str
    handler: str
    attempt: int

    def __post_init__(self) -> None:
        for name in (
            "node_id",
            "run_id",
            "campaign_sha256",
            "input_id",
            "target_id",
            "runtime_id",
            "handler",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )
        object.__setattr__(
            self,
            "attempt",
            _nonnegative_int("attempt", self.attempt),
        )
        if self.attempt == 0:
            raise ValidationError("attempt numbering starts at 1.")

    @property
    def request_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "run_id": self.run_id,
            "campaign_sha256": self.campaign_sha256,
            "input_id": self.input_id,
            "target_id": self.target_id,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
            "runtime_id": self.runtime_id,
            "handler": self.handler,
            "attempt": self.attempt,
        }


@dataclass(frozen=True, slots=True)
class DispatchResult:
    node_id: str
    run_id: str
    attempt: int
    status: AttemptStatus
    result_sha256: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    duration_seconds: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        object.__setattr__(self, "run_id", _text("run_id", self.run_id))
        object.__setattr__(
            self,
            "attempt",
            _nonnegative_int("attempt", self.attempt),
        )
        if self.attempt == 0:
            raise ValidationError("attempt numbering starts at 1.")

        if not isinstance(self.status, AttemptStatus):
            try:
                object.__setattr__(
                    self,
                    "status",
                    AttemptStatus(self.status),
                )
            except Exception as exc:
                raise ValidationError("invalid attempt status.") from exc

        if self.result_sha256 is not None:
            digest = _text("result_sha256", self.result_sha256).lower()
            if len(digest) != 64 or any(
                ch not in "0123456789abcdef"
                for ch in digest
            ):
                raise ValidationError(
                    "result_sha256 must be a 64-character hexadecimal digest."
                )
            object.__setattr__(self, "result_sha256", digest)

        object.__setattr__(
            self,
            "duration_seconds",
            _finite_nonnegative(
                "duration_seconds",
                self.duration_seconds,
            ),
        )

        if self.status == AttemptStatus.SUCCEEDED and self.result_sha256 is None:
            raise ValidationError(
                "successful dispatch result requires result_sha256."
            )

        if self.status == AttemptStatus.FAILED and not self.error_type:
            raise ValidationError(
                "failed dispatch result requires error_type."
            )

        object.__setattr__(
            self,
            "metadata",
            {
                str(key): self.metadata[key]
                for key in sorted(
                    self.metadata,
                    key=lambda item: str(item),
                )
            },
        )

    @property
    def dispatch_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "run_id": self.run_id,
            "attempt": self.attempt,
            "status": self.status.value,
            "result_sha256": self.result_sha256,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "duration_seconds": self.duration_seconds,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class NodeExecutionOutcome:
    node_id: str
    run_id: str
    ordinal: int
    wave_index: int
    status: ExecutionStatus
    attempts: tuple[DispatchResult, ...]
    terminal_result_sha256: str | None = None
    blocked_by: tuple[str, ...] = ()
    reason: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        object.__setattr__(self, "run_id", _text("run_id", self.run_id))
        object.__setattr__(
            self,
            "ordinal",
            _nonnegative_int("ordinal", self.ordinal),
        )
        object.__setattr__(
            self,
            "wave_index",
            _nonnegative_int("wave_index", self.wave_index),
        )
        if self.ordinal == 0 or self.wave_index == 0:
            raise ValidationError(
                "ordinal and wave_index numbering start at 1."
            )

        if not isinstance(self.status, ExecutionStatus):
            try:
                object.__setattr__(
                    self,
                    "status",
                    ExecutionStatus(self.status),
                )
            except Exception as exc:
                raise ValidationError("invalid execution status.") from exc

        attempts = tuple(
            sorted(
                self.attempts,
                key=lambda item: item.attempt,
            )
        )
        if any(not isinstance(item, DispatchResult) for item in attempts):
            raise ValidationError(
                "attempts must contain DispatchResult values."
            )
        object.__setattr__(self, "attempts", attempts)
        object.__setattr__(
            self,
            "blocked_by",
            tuple(sorted(set(self.blocked_by))),
        )

    @property
    def outcome_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "run_id": self.run_id,
            "ordinal": self.ordinal,
            "wave_index": self.wave_index,
            "status": self.status.value,
            "attempts": [
                item.to_dict()
                for item in self.attempts
            ],
            "terminal_result_sha256": self.terminal_result_sha256,
            "blocked_by": list(self.blocked_by),
            "reason": self.reason,
        }
