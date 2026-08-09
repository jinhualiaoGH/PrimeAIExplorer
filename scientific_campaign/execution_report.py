from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .execution_contracts import (
    ExecutionStatus,
    NodeExecutionOutcome,
)
from .identity import sha256_json


@dataclass(frozen=True, slots=True)
class CampaignExecutionReport:
    campaign_id: str
    campaign_sha256: str
    graph_sha256: str
    outcomes: tuple[NodeExecutionOutcome, ...]
    succeeded_count: int
    failed_count: int
    blocked_count: int
    skipped_count: int

    def __post_init__(self) -> None:
        outcomes = tuple(
            sorted(
                self.outcomes,
                key=lambda item: (item.ordinal, item.node_id),
            )
        )

        node_ids = [item.node_id for item in outcomes]
        if len(node_ids) != len(set(node_ids)):
            raise ValidationError(
                "execution report node outcomes must be unique."
            )

        counts = {
            ExecutionStatus.SUCCEEDED: 0,
            ExecutionStatus.FAILED: 0,
            ExecutionStatus.BLOCKED: 0,
            ExecutionStatus.SKIPPED: 0,
        }

        for outcome in outcomes:
            counts[outcome.status] += 1

        expected = (
            counts[ExecutionStatus.SUCCEEDED],
            counts[ExecutionStatus.FAILED],
            counts[ExecutionStatus.BLOCKED],
            counts[ExecutionStatus.SKIPPED],
        )
        supplied = (
            self.succeeded_count,
            self.failed_count,
            self.blocked_count,
            self.skipped_count,
        )

        if expected != supplied:
            raise ValidationError(
                "execution report status counts are inconsistent."
            )

        object.__setattr__(self, "outcomes", outcomes)

    @property
    def complete(self) -> bool:
        return (
            self.failed_count == 0
            and self.blocked_count == 0
            and self.skipped_count == 0
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k3.0",
            "campaign_id": self.campaign_id,
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "outcomes": [
                item.to_dict()
                for item in self.outcomes
            ],
            "succeeded_count": self.succeeded_count,
            "failed_count": self.failed_count,
            "blocked_count": self.blocked_count,
            "skipped_count": self.skipped_count,
        }

    @property
    def report_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["complete"] = self.complete
        payload["report_sha256"] = self.report_sha256
        return payload
