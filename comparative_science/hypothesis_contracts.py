from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .identity import canonical_metadata, sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


class HypothesisKind(str, Enum):
    ANOMALY = "anomaly"
    CLUSTER = "cluster"
    REGIME = "regime"
    DOMINANCE = "dominance"
    PERFORMANCE = "performance"


class EvidencePolarity(str, Enum):
    SUPPORTS = "supports"
    CONTRADICTS = "contradicts"
    NEUTRAL = "neutral"


class HypothesisStatus(str, Enum):
    PROPOSED = "proposed"
    SUPPORTED = "supported"
    MIXED = "mixed"
    CONTRADICTED = "contradicted"
    INSUFFICIENT = "insufficient"


@dataclass(frozen=True, slots=True)
class ScientificHypothesis:
    hypothesis_id: str
    kind: HypothesisKind
    statement: str
    subject_ids: tuple[str, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "hypothesis_id",
            _text("hypothesis_id", self.hypothesis_id),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )

        if not isinstance(self.kind, HypothesisKind):
            try:
                object.__setattr__(
                    self,
                    "kind",
                    HypothesisKind(self.kind),
                )
            except Exception as exc:
                raise ValidationError("invalid hypothesis kind.") from exc

        subject_ids = tuple(
            sorted(
                {
                    _text("subject_id", value)
                    for value in self.subject_ids
                }
            )
        )
        if not subject_ids:
            raise ValidationError(
                "scientific hypothesis requires at least one subject."
            )

        object.__setattr__(self, "subject_ids", subject_ids)
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    @property
    def hypothesis_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j7.0",
            "hypothesis_id": self.hypothesis_id,
            "kind": self.kind.value,
            "statement": self.statement,
            "subject_ids": list(self.subject_ids),
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class EvidenceRecord:
    evidence_id: str
    hypothesis_id: str
    source_layer: str
    source_sha256: str
    evidence_type: str
    polarity: EvidencePolarity
    strength: float
    summary: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in (
            "evidence_id",
            "hypothesis_id",
            "source_layer",
            "source_sha256",
            "evidence_type",
            "summary",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

        digest = self.source_sha256.lower()
        if len(digest) != 64 or any(
            ch not in "0123456789abcdef"
            for ch in digest
        ):
            raise ValidationError(
                "source_sha256 must be a 64-character hexadecimal digest."
            )
        object.__setattr__(self, "source_sha256", digest)

        if not isinstance(self.polarity, EvidencePolarity):
            try:
                object.__setattr__(
                    self,
                    "polarity",
                    EvidencePolarity(self.polarity),
                )
            except Exception as exc:
                raise ValidationError("invalid evidence polarity.") from exc

        strength = float(self.strength)
        if strength != strength or strength in (
            float("inf"),
            float("-inf"),
        ):
            raise ValidationError("evidence strength must be finite.")
        if not (0.0 <= strength <= 1.0):
            raise ValidationError(
                "evidence strength must be between 0 and 1."
            )
        object.__setattr__(self, "strength", strength)
        object.__setattr__(
            self,
            "metadata",
            canonical_metadata(self.metadata),
        )

    @property
    def evidence_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j7.0",
            "evidence_id": self.evidence_id,
            "hypothesis_id": self.hypothesis_id,
            "source_layer": self.source_layer,
            "source_sha256": self.source_sha256,
            "evidence_type": self.evidence_type,
            "polarity": self.polarity.value,
            "strength": self.strength,
            "summary": self.summary,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True, slots=True)
class EvidenceAssessment:
    hypothesis_id: str
    status: HypothesisStatus
    support_score: float
    contradiction_score: float
    neutral_score: float
    evidence_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.status, HypothesisStatus):
            try:
                object.__setattr__(
                    self,
                    "status",
                    HypothesisStatus(self.status),
                )
            except Exception as exc:
                raise ValidationError("invalid hypothesis status.") from exc

        object.__setattr__(
            self,
            "hypothesis_id",
            _text("hypothesis_id", self.hypothesis_id),
        )
        object.__setattr__(
            self,
            "evidence_ids",
            tuple(sorted(set(self.evidence_ids))),
        )

    @property
    def assessment_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j7.0",
            "hypothesis_id": self.hypothesis_id,
            "status": self.status.value,
            "support_score": self.support_score,
            "contradiction_score": self.contradiction_score,
            "neutral_score": self.neutral_score,
            "evidence_ids": list(self.evidence_ids),
        }
