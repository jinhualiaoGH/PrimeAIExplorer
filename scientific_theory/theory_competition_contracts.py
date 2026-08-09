from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name, value):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name, value):
    value = _text(name, value).lower()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _unit(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValidationError(f"{name} must be between 0.0 and 1.0.")
    return value


class TheoryCompetitionDisposition(str, Enum):
    LEADING = "leading"
    COMPETITIVE = "competitive"
    WEAK = "weak"
    REJECTED_INCONSISTENT = "rejected_inconsistent"
    REJECTED_UNFALSIFIABLE = "rejected_unfalsifiable"


class ConsistencyState(str, Enum):
    CONSISTENT = "consistent"
    TENSION = "tension"
    CONTRADICTORY = "contradictory"


@dataclass(frozen=True, slots=True)
class TheoryCompetitionPolicy:
    weight_coverage: float = 0.20
    weight_support: float = 0.20
    weight_parsimony: float = 0.15
    weight_prediction_distinctiveness: float = 0.15
    weight_falsifiability: float = 0.20
    weight_provenance_independence: float = 0.10
    contradiction_penalty: float = 0.35
    minimum_falsifiability: float = 0.25
    rejection_on_contradiction: bool = True

    def __post_init__(self):
        names = (
            "weight_coverage",
            "weight_support",
            "weight_parsimony",
            "weight_prediction_distinctiveness",
            "weight_falsifiability",
            "weight_provenance_independence",
        )
        weights = []
        for name in names:
            value = _unit(name, getattr(self, name))
            object.__setattr__(self, name, value)
            weights.append(value)

        if abs(sum(weights) - 1.0) > 1e-9:
            raise ValidationError(
                "theory competition metric weights must sum to 1.0."
            )

        object.__setattr__(
            self,
            "contradiction_penalty",
            _unit("contradiction_penalty", self.contradiction_penalty),
        )
        object.__setattr__(
            self,
            "minimum_falsifiability",
            _unit("minimum_falsifiability", self.minimum_falsifiability),
        )
        object.__setattr__(
            self,
            "rejection_on_contradiction",
            bool(self.rejection_on_contradiction),
        )

    def to_dict(self):
        return {
            "weight_coverage": self.weight_coverage,
            "weight_support": self.weight_support,
            "weight_parsimony": self.weight_parsimony,
            "weight_prediction_distinctiveness":
                self.weight_prediction_distinctiveness,
            "weight_falsifiability": self.weight_falsifiability,
            "weight_provenance_independence":
                self.weight_provenance_independence,
            "contradiction_penalty": self.contradiction_penalty,
            "minimum_falsifiability": self.minimum_falsifiability,
            "rejection_on_contradiction": self.rejection_on_contradiction,
        }

    @property
    def policy_sha256(self):
        return sha256_json({
            "schema_version": "n4.0",
            **self.to_dict(),
        })


@dataclass(frozen=True, slots=True)
class TheoryConsistencyAssessment:
    assessment_id: str
    left_theory_sha256: str
    right_theory_sha256: str
    state: ConsistencyState
    overlap: float
    contradiction_strength: float
    shared_prediction_metric_ids: tuple[str, ...] = ()

    def __post_init__(self):
        object.__setattr__(
            self,
            "assessment_id",
            _text("assessment_id", self.assessment_id),
        )
        left = _sha("left_theory_sha256", self.left_theory_sha256)
        right = _sha("right_theory_sha256", self.right_theory_sha256)
        if left == right:
            raise ValidationError(
                "consistency assessment requires distinct theories."
            )
        left, right = sorted((left, right))
        object.__setattr__(self, "left_theory_sha256", left)
        object.__setattr__(self, "right_theory_sha256", right)

        if not isinstance(self.state, ConsistencyState):
            raise ValidationError("state must be ConsistencyState.")

        object.__setattr__(self, "overlap", _unit("overlap", self.overlap))
        object.__setattr__(
            self,
            "contradiction_strength",
            _unit(
                "contradiction_strength",
                self.contradiction_strength,
            ),
        )
        metrics = tuple(sorted({
            _text("shared_prediction_metric_id", x)
            for x in self.shared_prediction_metric_ids
        }))
        object.__setattr__(
            self,
            "shared_prediction_metric_ids",
            metrics,
        )

    @property
    def assessment_sha256(self):
        return sha256_json({
            "schema_version": "n4.0",
            "left_theory_sha256": self.left_theory_sha256,
            "right_theory_sha256": self.right_theory_sha256,
            "state": self.state.value,
            "overlap": self.overlap,
            "contradiction_strength": self.contradiction_strength,
            "shared_prediction_metric_ids":
                list(self.shared_prediction_metric_ids),
        })


@dataclass(frozen=True, slots=True)
class TheoryCompetitionScore:
    theory_sha256: str
    explanatory_coverage: float
    evidence_support: float
    parsimony: float
    prediction_distinctiveness: float
    falsifiability: float
    provenance_independence: float
    contradiction_penalty: float
    composite_score: float
    disposition: TheoryCompetitionDisposition

    def __post_init__(self):
        object.__setattr__(
            self,
            "theory_sha256",
            _sha("theory_sha256", self.theory_sha256),
        )
        for name in (
            "explanatory_coverage",
            "evidence_support",
            "parsimony",
            "prediction_distinctiveness",
            "falsifiability",
            "provenance_independence",
            "contradiction_penalty",
            "composite_score",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

        if not isinstance(
            self.disposition,
            TheoryCompetitionDisposition,
        ):
            raise ValidationError(
                "disposition must be TheoryCompetitionDisposition."
            )

    @property
    def score_sha256(self):
        return sha256_json({
            "schema_version": "n4.0",
            "theory_sha256": self.theory_sha256,
            "explanatory_coverage": self.explanatory_coverage,
            "evidence_support": self.evidence_support,
            "parsimony": self.parsimony,
            "prediction_distinctiveness":
                self.prediction_distinctiveness,
            "falsifiability": self.falsifiability,
            "provenance_independence":
                self.provenance_independence,
            "contradiction_penalty": self.contradiction_penalty,
            "composite_score": self.composite_score,
            "disposition": self.disposition.value,
        })


@dataclass(frozen=True, slots=True)
class TheoryCompetitionResult:
    competition_id: str
    formation_result_sha256: str
    policy_sha256: str
    scores: tuple[TheoryCompetitionScore, ...]
    consistency_assessments: tuple[TheoryConsistencyAssessment, ...]

    def __post_init__(self):
        object.__setattr__(
            self,
            "competition_id",
            _text("competition_id", self.competition_id),
        )
        object.__setattr__(
            self,
            "formation_result_sha256",
            _sha(
                "formation_result_sha256",
                self.formation_result_sha256,
            ),
        )
        object.__setattr__(
            self,
            "policy_sha256",
            _sha("policy_sha256", self.policy_sha256),
        )

        scores = tuple(sorted(
            self.scores,
            key=lambda x: (-x.composite_score, x.theory_sha256),
        ))
        assessments = tuple(sorted(
            self.consistency_assessments,
            key=lambda x: x.assessment_sha256,
        ))

        if len(scores) < 2:
            raise ValidationError(
                "theory competition requires at least two theory scores."
            )
        theory_hashes = [x.theory_sha256 for x in scores]
        if len(theory_hashes) != len(set(theory_hashes)):
            raise ValidationError(
                "theory competition contains duplicate theory identities."
            )

        object.__setattr__(self, "scores", scores)
        object.__setattr__(
            self,
            "consistency_assessments",
            assessments,
        )

    @property
    def leading_score(self):
        return self.scores[0]

    @property
    def competition_sha256(self):
        return sha256_json({
            "schema_version": "n4.0",
            "formation_result_sha256":
                self.formation_result_sha256,
            "policy_sha256": self.policy_sha256,
            "score_sha256s": [
                x.score_sha256 for x in self.scores
            ],
            "assessment_sha256s": [
                x.assessment_sha256
                for x in self.consistency_assessments
            ],
        })

    def to_dict(self):
        return {
            "competition_id": self.competition_id,
            "competition_sha256": self.competition_sha256,
            "leading_theory_sha256":
                self.leading_score.theory_sha256,
        }
