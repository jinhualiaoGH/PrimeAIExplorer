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


class EvidenceDisposition(str, Enum):
    SUPPORTIVE = "supportive"
    MIXED = "mixed"
    CONTRADICTORY = "contradictory"
    INCONCLUSIVE = "inconclusive"


@dataclass(frozen=True, slots=True)
class CampaignEvidenceSummary:
    node_id: str
    result_sha256: str
    evidence_sha256: str
    disposition: EvidenceDisposition
    confidence: float
    information_gain: float
    uncertainty_remaining: float
    novelty_observed: float
    evidence_strength: float
    redundancy_observed: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        for name in ("result_sha256", "evidence_sha256"):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )
        if not isinstance(self.disposition, EvidenceDisposition):
            raise ValidationError(
                "disposition must be EvidenceDisposition."
            )
        for name in (
            "confidence",
            "information_gain",
            "uncertainty_remaining",
            "novelty_observed",
            "evidence_strength",
            "redundancy_observed",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "result_sha256": self.result_sha256,
            "evidence_sha256": self.evidence_sha256,
            "disposition": self.disposition.value,
            "confidence": self.confidence,
            "information_gain": self.information_gain,
            "uncertainty_remaining": self.uncertainty_remaining,
            "novelty_observed": self.novelty_observed,
            "evidence_strength": self.evidence_strength,
            "redundancy_observed": self.redundancy_observed,
        }

    @property
    def summary_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l5.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class FeedbackUpdatePolicy:
    information_gain_retention: float = 1.0
    uncertainty_retention: float = 1.0
    novelty_retention: float = 1.0
    evidence_retention: float = 1.0
    redundancy_retention: float = 1.0

    def __post_init__(self) -> None:
        for name in (
            "information_gain_retention",
            "uncertainty_retention",
            "novelty_retention",
            "evidence_retention",
            "redundancy_retention",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "information_gain_retention":
                self.information_gain_retention,
            "uncertainty_retention":
                self.uncertainty_retention,
            "novelty_retention":
                self.novelty_retention,
            "evidence_retention":
                self.evidence_retention,
            "redundancy_retention":
                self.redundancy_retention,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "l5.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class CampaignFeedbackRecord:
    node_id: str
    previous_signal_sha256: str
    evidence_summary_sha256: str
    updated_signal_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "node_id", _text("node_id", self.node_id))
        for name in (
            "previous_signal_sha256",
            "evidence_summary_sha256",
            "updated_signal_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "previous_signal_sha256": self.previous_signal_sha256,
            "evidence_summary_sha256": self.evidence_summary_sha256,
            "updated_signal_sha256": self.updated_signal_sha256,
        }


@dataclass(frozen=True, slots=True)
class EvidenceFeedbackResult:
    feedback_id: str
    program_id: str
    program_sha256: str
    portfolio_sha256: str
    policy_sha256: str
    completed_node_ids: tuple[str, ...]
    records: tuple[CampaignFeedbackRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "feedback_id",
            _text("feedback_id", self.feedback_id),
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
        records = tuple(
            sorted(
                self.records,
                key=lambda item: item.node_id,
            )
        )
        ids = [item.node_id for item in records]
        if len(ids) != len(set(ids)):
            raise ValidationError(
                "feedback records must have unique node IDs."
            )
        object.__setattr__(self, "completed_node_ids", completed)
        object.__setattr__(self, "records", records)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l5.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "policy_sha256": self.policy_sha256,
            "completed_node_ids": list(self.completed_node_ids),
            "records": [item.to_dict() for item in self.records],
        }

    @property
    def feedback_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["feedback_id"] = self.feedback_id
        payload["feedback_sha256"] = self.feedback_sha256
        return payload
