from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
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


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite.")
    return value


def _unit(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


class CandidateEvaluationDecision(str, Enum):
    PROMOTE = "promote"
    HOLD = "hold"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class CandidateEvaluationPolicy:
    salience_weight: float = 0.30
    novelty_weight: float = 0.25
    reproducibility_weight: float = 0.30
    signal_strength_weight: float = 0.15
    promote_threshold: float = 0.75
    reject_threshold: float = 0.35

    def __post_init__(self) -> None:
        for name in (
            "salience_weight",
            "novelty_weight",
            "reproducibility_weight",
            "signal_strength_weight",
            "promote_threshold",
            "reject_threshold",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

        total = (
            self.salience_weight
            + self.novelty_weight
            + self.reproducibility_weight
            + self.signal_strength_weight
        )

        if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-12):
            raise ValidationError(
                "candidate evaluation weights must sum to 1.0."
            )

        if self.reject_threshold >= self.promote_threshold:
            raise ValidationError(
                "reject_threshold must be lower than promote_threshold."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "salience_weight": self.salience_weight,
            "novelty_weight": self.novelty_weight,
            "reproducibility_weight": self.reproducibility_weight,
            "signal_strength_weight": self.signal_strength_weight,
            "promote_threshold": self.promote_threshold,
            "reject_threshold": self.reject_threshold,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m3.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class CandidateEvaluationRecord:
    candidate_id: str
    candidate_sha256: str
    mean_signal_strength: float
    score: float
    decision: CandidateEvaluationDecision
    rank: int

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "candidate_id",
            _text("candidate_id", self.candidate_id),
        )
        object.__setattr__(
            self,
            "candidate_sha256",
            _sha("candidate_sha256", self.candidate_sha256),
        )
        object.__setattr__(
            self,
            "mean_signal_strength",
            _unit("mean_signal_strength", self.mean_signal_strength),
        )
        object.__setattr__(
            self,
            "score",
            _unit("score", self.score),
        )
        if not isinstance(self.decision, CandidateEvaluationDecision):
            raise ValidationError(
                "decision must be CandidateEvaluationDecision."
            )
        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank < 1:
            raise ValidationError(
                "rank must be a positive integer."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m3.0",
            "candidate_sha256": self.candidate_sha256,
            "mean_signal_strength": self.mean_signal_strength,
            "score": self.score,
            "decision": self.decision.value,
            "rank": self.rank,
        }

    @property
    def evaluation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["candidate_id"] = self.candidate_id
        payload["evaluation_sha256"] = self.evaluation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class CandidateRankingResult:
    ranking_id: str
    program_id: str
    program_sha256: str
    source_batch_sha256: str
    policy_sha256: str
    records: tuple[CandidateEvaluationRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "ranking_id",
            _text("ranking_id", self.ranking_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )

        for name in (
            "program_sha256",
            "source_batch_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        records = tuple(
            sorted(
                self.records,
                key=lambda item: (
                    item.rank,
                    item.candidate_sha256,
                ),
            )
        )

        if not records:
            raise ValidationError(
                "candidate ranking requires evaluation records."
            )
        if any(
            not isinstance(item, CandidateEvaluationRecord)
            for item in records
        ):
            raise ValidationError(
                "records must contain CandidateEvaluationRecord values."
            )

        candidate_hashes = [item.candidate_sha256 for item in records]
        if len(candidate_hashes) != len(set(candidate_hashes)):
            raise ValidationError(
                "candidate ranking contains duplicate candidate identities."
            )

        ranks = [item.rank for item in records]
        if ranks != list(range(1, len(records) + 1)):
            raise ValidationError(
                "candidate ranking ranks must be contiguous from 1."
            )

        object.__setattr__(self, "records", records)

    @property
    def promoted_records(self) -> tuple[CandidateEvaluationRecord, ...]:
        return tuple(
            item
            for item in self.records
            if item.decision is CandidateEvaluationDecision.PROMOTE
        )

    @property
    def held_records(self) -> tuple[CandidateEvaluationRecord, ...]:
        return tuple(
            item
            for item in self.records
            if item.decision is CandidateEvaluationDecision.HOLD
        )

    @property
    def rejected_records(self) -> tuple[CandidateEvaluationRecord, ...]:
        return tuple(
            item
            for item in self.records
            if item.decision is CandidateEvaluationDecision.REJECT
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m3.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "source_batch_sha256": self.source_batch_sha256,
            "policy_sha256": self.policy_sha256,
            "record_sha256s": [
                item.evaluation_sha256
                for item in self.records
            ],
        }

    @property
    def ranking_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["ranking_id"] = self.ranking_id
        payload["records"] = [
            item.to_dict()
            for item in self.records
        ]
        payload["ranking_sha256"] = self.ranking_sha256
        return payload
