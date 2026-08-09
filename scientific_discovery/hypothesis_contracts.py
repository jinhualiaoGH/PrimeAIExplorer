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


def _signed_unit(name: str, value: float) -> float:
    value = _finite(name, value)
    if value < -1.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between -1.0 and 1.0."
        )
    return value


class ScientificHypothesisKind(str, Enum):
    STRUCTURAL = "structural"
    NULL = "null"
    ARTIFACT = "artifact"


class HypothesisExpectedRelation(str, Enum):
    INCREASE = "increase"
    DECREASE = "decrease"
    STABLE = "stable"
    SHIFT = "shift"
    DISAPPEAR = "disappear"
    REPLICATE = "replicate"


class HypothesisCompetitionDecision(str, Enum):
    SUPPORT = "support"
    HOLD = "hold"
    REJECT = "reject"


@dataclass(frozen=True, slots=True)
class HypothesisPrediction:
    prediction_id: str
    metric_id: str
    statement: str
    expected_relation: HypothesisExpectedRelation
    discriminating_power: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "prediction_id",
            _text("prediction_id", self.prediction_id),
        )
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        if not isinstance(
            self.expected_relation,
            HypothesisExpectedRelation,
        ):
            raise ValidationError(
                "expected_relation must be HypothesisExpectedRelation."
            )
        object.__setattr__(
            self,
            "discriminating_power",
            _unit(
                "discriminating_power",
                self.discriminating_power,
            ),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "prediction_id": self.prediction_id,
            "metric_id": self.metric_id,
            "statement": self.statement,
            "expected_relation": self.expected_relation.value,
            "discriminating_power": self.discriminating_power,
        }

    @property
    def prediction_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["prediction_sha256"] = self.prediction_sha256
        return payload


@dataclass(frozen=True, slots=True)
class ScientificHypothesis:
    hypothesis_id: str
    source_candidate_sha256: str
    kind: ScientificHypothesisKind
    statement: str
    rationale: str
    predictions: tuple[HypothesisPrediction, ...]
    prior_plausibility: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "hypothesis_id",
            _text("hypothesis_id", self.hypothesis_id),
        )
        object.__setattr__(
            self,
            "source_candidate_sha256",
            _sha(
                "source_candidate_sha256",
                self.source_candidate_sha256,
            ),
        )
        if not isinstance(self.kind, ScientificHypothesisKind):
            raise ValidationError(
                "kind must be ScientificHypothesisKind."
            )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        object.__setattr__(
            self,
            "rationale",
            _text("rationale", self.rationale),
        )

        predictions = tuple(
            sorted(
                self.predictions,
                key=lambda item: item.prediction_sha256,
            )
        )
        if not predictions:
            raise ValidationError(
                "scientific hypothesis requires predictions."
            )
        if any(
            not isinstance(item, HypothesisPrediction)
            for item in predictions
        ):
            raise ValidationError(
                "predictions must contain HypothesisPrediction values."
            )
        prediction_hashes = [
            item.prediction_sha256
            for item in predictions
        ]
        if len(prediction_hashes) != len(set(prediction_hashes)):
            raise ValidationError(
                "scientific hypothesis contains duplicate predictions."
            )
        object.__setattr__(self, "predictions", predictions)
        object.__setattr__(
            self,
            "prior_plausibility",
            _unit("prior_plausibility", self.prior_plausibility),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "source_candidate_sha256":
                self.source_candidate_sha256,
            "kind": self.kind.value,
            "statement": self.statement,
            "rationale": self.rationale,
            "prediction_sha256s": [
                item.prediction_sha256
                for item in self.predictions
            ],
            "prior_plausibility": self.prior_plausibility,
        }

    @property
    def hypothesis_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["hypothesis_id"] = self.hypothesis_id
        payload["predictions"] = [
            item.to_dict()
            for item in self.predictions
        ]
        payload["hypothesis_sha256"] = self.hypothesis_sha256
        return payload


@dataclass(frozen=True, slots=True)
class HypothesisGenerationPolicy:
    minimum_candidate_score: float = 0.75
    structural_prior: float = 0.60
    null_prior: float = 0.25
    artifact_prior: float = 0.15
    include_null_alternative: bool = True
    include_artifact_alternative: bool = True

    def __post_init__(self) -> None:
        for name in (
            "minimum_candidate_score",
            "structural_prior",
            "null_prior",
            "artifact_prior",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )
        object.__setattr__(
            self,
            "include_null_alternative",
            bool(self.include_null_alternative),
        )
        object.__setattr__(
            self,
            "include_artifact_alternative",
            bool(self.include_artifact_alternative),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_candidate_score": self.minimum_candidate_score,
            "structural_prior": self.structural_prior,
            "null_prior": self.null_prior,
            "artifact_prior": self.artifact_prior,
            "include_null_alternative":
                self.include_null_alternative,
            "include_artifact_alternative":
                self.include_artifact_alternative,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m4.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class HypothesisGenerationResult:
    generation_id: str
    program_id: str
    program_sha256: str
    source_batch_sha256: str
    source_ranking_sha256: str
    policy_sha256: str
    hypotheses: tuple[ScientificHypothesis, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "generation_id",
            _text("generation_id", self.generation_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "source_batch_sha256",
            "source_ranking_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        hypotheses = tuple(
            sorted(
                self.hypotheses,
                key=lambda item: item.hypothesis_sha256,
            )
        )
        if not hypotheses:
            raise ValidationError(
                "hypothesis generation requires hypotheses."
            )
        if any(
            not isinstance(item, ScientificHypothesis)
            for item in hypotheses
        ):
            raise ValidationError(
                "hypotheses must contain ScientificHypothesis values."
            )
        hashes = [item.hypothesis_sha256 for item in hypotheses]
        if len(hashes) != len(set(hashes)):
            raise ValidationError(
                "hypothesis generation contains duplicate hypotheses."
            )
        object.__setattr__(self, "hypotheses", hypotheses)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "source_batch_sha256": self.source_batch_sha256,
            "source_ranking_sha256": self.source_ranking_sha256,
            "policy_sha256": self.policy_sha256,
            "hypothesis_sha256s": [
                item.hypothesis_sha256
                for item in self.hypotheses
            ],
        }

    @property
    def generation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["generation_id"] = self.generation_id
        payload["hypotheses"] = [
            item.to_dict()
            for item in self.hypotheses
        ]
        payload["generation_sha256"] = self.generation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class HypothesisEvidenceLink:
    evidence_id: str
    evidence_sha256: str
    hypothesis_sha256: str
    support: float
    reliability: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "evidence_id",
            _text("evidence_id", self.evidence_id),
        )
        object.__setattr__(
            self,
            "evidence_sha256",
            _sha("evidence_sha256", self.evidence_sha256),
        )
        object.__setattr__(
            self,
            "hypothesis_sha256",
            _sha("hypothesis_sha256", self.hypothesis_sha256),
        )
        object.__setattr__(
            self,
            "support",
            _signed_unit("support", self.support),
        )
        object.__setattr__(
            self,
            "reliability",
            _unit("reliability", self.reliability),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "evidence_sha256": self.evidence_sha256,
            "hypothesis_sha256": self.hypothesis_sha256,
            "support": self.support,
            "reliability": self.reliability,
        }

    @property
    def link_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["evidence_id"] = self.evidence_id
        payload["link_sha256"] = self.link_sha256
        return payload


@dataclass(frozen=True, slots=True)
class HypothesisCompetitionPolicy:
    evidence_weight: float = 0.75
    prior_weight: float = 0.25
    support_threshold: float = 0.70
    reject_threshold: float = 0.35

    def __post_init__(self) -> None:
        for name in (
            "evidence_weight",
            "prior_weight",
            "support_threshold",
            "reject_threshold",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

        if not math.isclose(
            self.evidence_weight + self.prior_weight,
            1.0,
            rel_tol=0.0,
            abs_tol=1e-12,
        ):
            raise ValidationError(
                "hypothesis competition weights must sum to 1.0."
            )
        if self.reject_threshold >= self.support_threshold:
            raise ValidationError(
                "reject_threshold must be lower than support_threshold."
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_weight": self.evidence_weight,
            "prior_weight": self.prior_weight,
            "support_threshold": self.support_threshold,
            "reject_threshold": self.reject_threshold,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m4.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class HypothesisEvaluationRecord:
    hypothesis_id: str
    hypothesis_sha256: str
    evidence_score: float
    competition_score: float
    decision: HypothesisCompetitionDecision
    rank: int

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "hypothesis_id",
            _text("hypothesis_id", self.hypothesis_id),
        )
        object.__setattr__(
            self,
            "hypothesis_sha256",
            _sha("hypothesis_sha256", self.hypothesis_sha256),
        )
        object.__setattr__(
            self,
            "evidence_score",
            _unit("evidence_score", self.evidence_score),
        )
        object.__setattr__(
            self,
            "competition_score",
            _unit("competition_score", self.competition_score),
        )
        if not isinstance(
            self.decision,
            HypothesisCompetitionDecision,
        ):
            raise ValidationError(
                "decision must be HypothesisCompetitionDecision."
            )
        if isinstance(self.rank, bool) or not isinstance(self.rank, int) or self.rank < 1:
            raise ValidationError(
                "rank must be a positive integer."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "hypothesis_sha256": self.hypothesis_sha256,
            "evidence_score": self.evidence_score,
            "competition_score": self.competition_score,
            "decision": self.decision.value,
            "rank": self.rank,
        }

    @property
    def evaluation_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["hypothesis_id"] = self.hypothesis_id
        payload["evaluation_sha256"] = self.evaluation_sha256
        return payload


@dataclass(frozen=True, slots=True)
class HypothesisCompetitionResult:
    competition_id: str
    program_id: str
    program_sha256: str
    generation_sha256: str
    policy_sha256: str
    evidence_link_sha256s: tuple[str, ...]
    records: tuple[HypothesisEvaluationRecord, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "competition_id",
            _text("competition_id", self.competition_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        for name in (
            "program_sha256",
            "generation_sha256",
            "policy_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        links = tuple(
            sorted(
                {
                    _sha("evidence_link_sha256", item)
                    for item in self.evidence_link_sha256s
                }
            )
        )
        if not links:
            raise ValidationError(
                "hypothesis competition requires evidence links."
            )

        records = tuple(
            sorted(
                self.records,
                key=lambda item: (
                    item.rank,
                    item.hypothesis_sha256,
                ),
            )
        )
        if not records:
            raise ValidationError(
                "hypothesis competition requires records."
            )
        if any(
            not isinstance(item, HypothesisEvaluationRecord)
            for item in records
        ):
            raise ValidationError(
                "records must contain HypothesisEvaluationRecord values."
            )
        ranks = [item.rank for item in records]
        if ranks != list(range(1, len(records) + 1)):
            raise ValidationError(
                "hypothesis ranks must be contiguous from 1."
            )

        object.__setattr__(
            self,
            "evidence_link_sha256s",
            links,
        )
        object.__setattr__(self, "records", records)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m4.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "generation_sha256": self.generation_sha256,
            "policy_sha256": self.policy_sha256,
            "evidence_link_sha256s": list(
                self.evidence_link_sha256s
            ),
            "record_sha256s": [
                item.evaluation_sha256
                for item in self.records
            ],
        }

    @property
    def competition_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["competition_id"] = self.competition_id
        payload["records"] = [
            item.to_dict()
            for item in self.records
        ]
        payload["competition_sha256"] = self.competition_sha256
        return payload
