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


class ReplanDecision(str, Enum):
    KEEP = "keep"
    COMPLETE = "complete"
    RETIRE_LOW_VALUE = "retire_low_value"
    BLOCKED_DEPENDENCY = "blocked_dependency"


@dataclass(frozen=True, slots=True)
class PortfolioReplanningPolicy:
    minimum_remaining_score: float = 0.0
    retire_completed: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.minimum_remaining_score, bool) or not isinstance(
            self.minimum_remaining_score,
            (int, float),
        ):
            raise ValidationError(
                "minimum_remaining_score must be numeric."
            )
        if float(self.minimum_remaining_score) < 0.0:
            raise ValidationError(
                "minimum_remaining_score must be non-negative."
            )
        object.__setattr__(
            self,
            "minimum_remaining_score",
            float(self.minimum_remaining_score),
        )
        object.__setattr__(
            self,
            "retire_completed",
            bool(self.retire_completed),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_remaining_score": self.minimum_remaining_score,
            "retire_completed": self.retire_completed,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l6.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class PortfolioReplanRecord:
    node_id: str
    ordinal: int
    decision: ReplanDecision
    score: float
    reason: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "node_id",
            _text("node_id", self.node_id),
        )
        object.__setattr__(
            self,
            "ordinal",
            _nonnegative_int("ordinal", self.ordinal),
        )
        if not isinstance(self.decision, ReplanDecision):
            raise ValidationError(
                "decision must be ReplanDecision."
            )
        if isinstance(self.score, bool) or not isinstance(
            self.score,
            (int, float),
        ):
            raise ValidationError("score must be numeric.")
        object.__setattr__(self, "score", float(self.score))
        if self.reason:
            object.__setattr__(
                self,
                "reason",
                self.reason.strip(),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "ordinal": self.ordinal,
            "decision": self.decision.value,
            "score": self.score,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class AdaptivePortfolioRevision:
    revision_id: str
    program_id: str
    program_sha256: str
    source_portfolio_sha256: str
    feedback_sha256: str
    selection_sha256: str
    policy_sha256: str
    completed_node_ids: tuple[str, ...]
    active_node_ids: tuple[str, ...]
    retired_node_ids: tuple[str, ...]
    records: tuple[PortfolioReplanRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "revision_id",
            _text("revision_id", self.revision_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "source_portfolio_sha256",
            "feedback_sha256",
            "selection_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        completed = tuple(sorted(set(self.completed_node_ids)))
        active = tuple(sorted(set(self.active_node_ids)))
        retired = tuple(sorted(set(self.retired_node_ids)))

        if set(active) & set(retired):
            raise ValidationError(
                "active and retired node sets must be disjoint."
            )

        records = tuple(
            sorted(
                self.records,
                key=lambda item: (
                    item.ordinal,
                    item.node_id,
                ),
            )
        )

        ids = [item.node_id for item in records]
        if len(ids) != len(set(ids)):
            raise ValidationError(
                "replan records must have unique node IDs."
            )

        object.__setattr__(self, "completed_node_ids", completed)
        object.__setattr__(self, "active_node_ids", active)
        object.__setattr__(self, "retired_node_ids", retired)
        object.__setattr__(self, "records", records)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l6.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "source_portfolio_sha256": self.source_portfolio_sha256,
            "feedback_sha256": self.feedback_sha256,
            "selection_sha256": self.selection_sha256,
            "policy_sha256": self.policy_sha256,
            "completed_node_ids": list(self.completed_node_ids),
            "active_node_ids": list(self.active_node_ids),
            "retired_node_ids": list(self.retired_node_ids),
            "records": [item.to_dict() for item in self.records],
        }

    @property
    def revision_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["revision_id"] = self.revision_id
        payload["revision_sha256"] = self.revision_sha256
        return payload
