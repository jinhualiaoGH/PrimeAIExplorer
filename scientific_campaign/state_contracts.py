from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError

from .execution_contracts import (
    ExecutionStatus,
    NodeExecutionOutcome,
)
from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


class CampaignStateStatus(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    INTERRUPTED = "interrupted"
    COMPLETE = "complete"


@dataclass(frozen=True, slots=True)
class CampaignStateSnapshot:
    campaign_id: str
    campaign_sha256: str
    graph_sha256: str
    status: CampaignStateStatus
    outcomes: tuple[NodeExecutionOutcome, ...]

    def __post_init__(self) -> None:
        for name in (
            "campaign_id",
            "campaign_sha256",
            "graph_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

        if not isinstance(self.status, CampaignStateStatus):
            try:
                object.__setattr__(
                    self,
                    "status",
                    CampaignStateStatus(self.status),
                )
            except Exception as exc:
                raise ValidationError(
                    "invalid campaign state status."
                ) from exc

        outcomes = tuple(
            sorted(
                self.outcomes,
                key=lambda item: (item.ordinal, item.node_id),
            )
        )

        if any(
            not isinstance(item, NodeExecutionOutcome)
            for item in outcomes
        ):
            raise ValidationError(
                "outcomes must contain NodeExecutionOutcome values."
            )

        node_ids = [
            item.node_id
            for item in outcomes
        ]
        if len(node_ids) != len(set(node_ids)):
            raise ValidationError(
                "campaign state snapshot node IDs must be unique."
            )

        run_ids = [
            item.run_id
            for item in outcomes
        ]
        if len(run_ids) != len(set(run_ids)):
            raise ValidationError(
                "campaign state snapshot run IDs must be unique."
            )

        object.__setattr__(self, "outcomes", outcomes)

    @property
    def successful_node_ids(self) -> tuple[str, ...]:
        return tuple(
            item.node_id
            for item in self.outcomes
            if item.status == ExecutionStatus.SUCCEEDED
        )

    @property
    def terminal_node_ids(self) -> tuple[str, ...]:
        return tuple(
            item.node_id
            for item in self.outcomes
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k4.0",
            "campaign_id": self.campaign_id,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "status": self.status.value,
            "outcomes": [
                item.to_dict()
                for item in self.outcomes
            ],
        }

    @property
    def state_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["successful_node_ids"] = list(
            self.successful_node_ids
        )
        payload["terminal_node_ids"] = list(
            self.terminal_node_ids
        )
        payload["state_sha256"] = self.state_sha256
        return payload


@dataclass(frozen=True, slots=True)
class CampaignCheckpoint:
    checkpoint_id: str
    campaign_sha256: str
    graph_sha256: str
    state_sha256: str
    locator: str

    def __post_init__(self) -> None:
        for name in (
            "checkpoint_id",
            "campaign_sha256",
            "graph_sha256",
            "state_sha256",
            "locator",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

    @property
    def checkpoint_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "k4.0",
            "checkpoint_id": self.checkpoint_id,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "state_sha256": self.state_sha256,
            "locator": self.locator,
        }


@dataclass(frozen=True, slots=True)
class ResumePlan:
    campaign_sha256: str
    graph_sha256: str
    checkpoint_state_sha256: str
    protected_success_node_ids: tuple[str, ...]
    resume_node_ids: tuple[str, ...]
    satisfied_node_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        protected = tuple(sorted(set(self.protected_success_node_ids)))
        resume = tuple(sorted(set(self.resume_node_ids)))
        satisfied = tuple(sorted(set(self.satisfied_node_ids)))

        if set(protected) & set(resume):
            raise ValidationError(
                "validated successful nodes cannot appear in resume set."
            )

        object.__setattr__(
            self,
            "protected_success_node_ids",
            protected,
        )
        object.__setattr__(
            self,
            "resume_node_ids",
            resume,
        )
        object.__setattr__(
            self,
            "satisfied_node_ids",
            satisfied,
        )

    @property
    def resume_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "k4.0",
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "checkpoint_state_sha256":
                self.checkpoint_state_sha256,
            "protected_success_node_ids": list(
                self.protected_success_node_ids
            ),
            "resume_node_ids": list(self.resume_node_ids),
            "satisfied_node_ids": list(self.satisfied_node_ids),
        }
