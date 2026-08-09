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


def _unit(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


def _nonnegative(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if value < 0.0:
        raise ValidationError(f"{name} must be non-negative.")
    return value


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{name} must be a positive integer.")
    return value


class CampaignSelectionDecision(str, Enum):
    SELECTED = "selected"
    REJECTED_THRESHOLD = "rejected_threshold"
    REJECTED_LIMIT = "rejected_limit"
    BLOCKED_DEPENDENCY = "blocked_dependency"


@dataclass(frozen=True, slots=True)
class CampaignDecisionSignal:
    node_id: str
    expected_information_gain: float
    uncertainty_reduction: float
    novelty_value: float
    evidence_value: float
    redundancy_penalty: float = 0.0

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        for name in (
            "expected_information_gain",
            "uncertainty_reduction",
            "novelty_value",
            "evidence_value",
            "redundancy_penalty",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "expected_information_gain": self.expected_information_gain,
            "uncertainty_reduction": self.uncertainty_reduction,
            "novelty_value": self.novelty_value,
            "evidence_value": self.evidence_value,
            "redundancy_penalty": self.redundancy_penalty,
        }

    @property
    def signal_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l4.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class CampaignSelectionPolicy:
    minimum_score: float = 0.0
    max_selected_campaigns: int = 1
    objective_priority_weight: float = 1.0
    information_gain_weight: float = 1.0
    uncertainty_reduction_weight: float = 1.0
    novelty_weight: float = 1.0
    evidence_value_weight: float = 1.0
    redundancy_penalty_weight: float = 1.0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "minimum_score",
            _nonnegative("minimum_score", self.minimum_score),
        )
        object.__setattr__(
            self,
            "max_selected_campaigns",
            _positive_int(
                "max_selected_campaigns",
                self.max_selected_campaigns,
            ),
        )
        for name in (
            "objective_priority_weight",
            "information_gain_weight",
            "uncertainty_reduction_weight",
            "novelty_weight",
            "evidence_value_weight",
            "redundancy_penalty_weight",
        ):
            object.__setattr__(
                self,
                name,
                _nonnegative(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_score": self.minimum_score,
            "max_selected_campaigns": self.max_selected_campaigns,
            "objective_priority_weight": self.objective_priority_weight,
            "information_gain_weight": self.information_gain_weight,
            "uncertainty_reduction_weight": self.uncertainty_reduction_weight,
            "novelty_weight": self.novelty_weight,
            "evidence_value_weight": self.evidence_value_weight,
            "redundancy_penalty_weight": self.redundancy_penalty_weight,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l4.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class CampaignPriorityScore:
    node_id: str
    objective_id: str
    objective_priority_value: float
    signal_sha256: str
    total_score: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        object.__setattr__(
            self,
            "objective_id",
            _text("objective_id", self.objective_id),
        )
        object.__setattr__(
            self,
            "objective_priority_value",
            _unit(
                "objective_priority_value",
                self.objective_priority_value,
            ),
        )
        object.__setattr__(
            self,
            "signal_sha256",
            _sha("signal_sha256", self.signal_sha256),
        )
        if isinstance(self.total_score, bool) or not isinstance(
            self.total_score,
            (int, float),
        ):
            raise ValidationError("total_score must be numeric.")
        object.__setattr__(
            self,
            "total_score",
            float(self.total_score),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "objective_id": self.objective_id,
            "objective_priority_value": self.objective_priority_value,
            "signal_sha256": self.signal_sha256,
            "total_score": self.total_score,
        }


@dataclass(frozen=True, slots=True)
class CampaignSelectionRecord:
    rank: int
    node_id: str
    decision: CampaignSelectionDecision
    total_score: float
    reason: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank < 0:
            raise ValidationError("rank must be a non-negative integer.")
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        if not isinstance(self.decision, CampaignSelectionDecision):
            raise ValidationError(
                "decision must be CampaignSelectionDecision."
            )
        if isinstance(self.total_score, bool) or not isinstance(
            self.total_score,
            (int, float),
        ):
            raise ValidationError("total_score must be numeric.")
        object.__setattr__(self, "total_score", float(self.total_score))
        if self.reason:
            object.__setattr__(self, "reason", self.reason.strip())

    def to_dict(self) -> dict[str, Any]:
        return {
            "rank": self.rank,
            "node_id": self.node_id,
            "decision": self.decision.value,
            "total_score": self.total_score,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class CampaignSelectionResult:
    selection_id: str
    program_id: str
    program_sha256: str
    portfolio_sha256: str
    policy_sha256: str
    completed_node_ids: tuple[str, ...]
    scores: tuple[CampaignPriorityScore, ...]
    records: tuple[CampaignSelectionRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "selection_id",
            _text("selection_id", self.selection_id),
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

        completed = tuple(
            sorted(
                {
                    _text("completed_node_id", item)
                    for item in self.completed_node_ids
                }
            )
        )
        scores = tuple(
            sorted(
                self.scores,
                key=lambda item: item.node_id,
            )
        )
        records = tuple(
            sorted(
                self.records,
                key=lambda item: (
                    item.rank,
                    item.node_id,
                ),
            )
        )

        score_ids = [item.node_id for item in scores]
        record_ids = [item.node_id for item in records]

        if len(score_ids) != len(set(score_ids)):
            raise ValidationError("score node IDs must be unique.")
        if len(record_ids) != len(set(record_ids)):
            raise ValidationError("record node IDs must be unique.")

        object.__setattr__(self, "completed_node_ids", completed)
        object.__setattr__(self, "scores", scores)
        object.__setattr__(self, "records", records)

    @property
    def selected_node_ids(self) -> tuple[str, ...]:
        return tuple(
            item.node_id
            for item in self.records
            if item.decision is CampaignSelectionDecision.SELECTED
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l4.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "policy_sha256": self.policy_sha256,
            "completed_node_ids": list(self.completed_node_ids),
            "scores": [item.to_dict() for item in self.scores],
            "records": [item.to_dict() for item in self.records],
        }

    @property
    def selection_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["selection_id"] = self.selection_id
        payload["selected_node_ids"] = list(self.selected_node_ids)
        payload["selection_sha256"] = self.selection_sha256
        return payload
