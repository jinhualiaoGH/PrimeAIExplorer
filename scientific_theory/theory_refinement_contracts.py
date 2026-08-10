"""Phase N5 contracts for automated theory refinement and evolution."""

from __future__ import annotations

from dataclasses import dataclass
import math
from enum import Enum
from typing import Tuple


class TheoryRefinementReason(str, Enum):
    CONSISTENCY = "consistency"
    FALSIFIABILITY = "falsifiability"
    EVIDENCE_COVERAGE = "evidence_coverage"
    EXPLANATORY_POWER = "explanatory_power"
    PARSIMONY = "parsimony"
    COMPETITION = "competition"


class TheoryRefinementDisposition(str, Enum):
    IMPROVED = "improved"
    NEUTRAL = "neutral"
    DEGRADED = "degraded"


@dataclass(frozen=True)
class TheoryRefinementPolicy:
    minimum_improvement: float = 0.05
    complexity_penalty: float = 0.10
    preserve_falsifiability: bool = True
    preserve_consistency: bool = True

    def __post_init__(self) -> None:
        if not 0.0 <= self.minimum_improvement <= 1.0:
            raise ValueError(
                "minimum_improvement must be between 0 and 1."
            )

        if not 0.0 <= self.complexity_penalty <= 1.0:
            raise ValueError(
                "complexity_penalty must be between 0 and 1."
            )


@dataclass(frozen=True)
class TheoryRefinementTarget:
    target_id: str
    theory_id: str
    reason: TheoryRefinementReason
    description: str
    severity: float

    def __post_init__(self) -> None:
        if not self.target_id:
            raise ValueError("target_id must be non-empty.")

        if not self.theory_id:
            raise ValueError("theory_id must be non-empty.")

        if not self.description:
            raise ValueError("description must be non-empty.")

        if not 0.0 <= self.severity <= 1.0:
            raise ValueError(
                "severity must be between 0 and 1."
            )


@dataclass(frozen=True)
class TheoryRevisionCandidate:
    revision_id: str
    parent_theory_id: str
    target_ids: Tuple[str, ...]
    description: str
    explanatory_score: float
    consistency_score: float
    falsifiability_score: float
    complexity_score: float

    def __post_init__(self) -> None:
        if not self.revision_id:
            raise ValueError("revision_id must be non-empty.")

        if not self.parent_theory_id:
            raise ValueError(
                "parent_theory_id must be non-empty."
            )

        if not self.target_ids:
            raise ValueError(
                "revision candidate must address at least one target."
            )

        if not self.description:
            raise ValueError("description must be non-empty.")

        for name, value in (
            ("explanatory_score", self.explanatory_score),
            ("consistency_score", self.consistency_score),
            ("falsifiability_score", self.falsifiability_score),
            ("complexity_score", self.complexity_score),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError(
                    f"{name} must be between 0 and 1."
                )


@dataclass(frozen=True)
class TheoryEvolutionRecord:
    evolution_id: str
    parent_theory_id: str
    revision_id: str
    disposition: TheoryRefinementDisposition
    baseline_score: float
    revised_score: float
    improvement: float
    reasons: Tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.evolution_id:
            raise ValueError("evolution_id must be non-empty.")

        if not self.parent_theory_id:
            raise ValueError(
                "parent_theory_id must be non-empty."
            )

        if not self.revision_id:
            raise ValueError("revision_id must be non-empty.")

        if not isinstance(
            self.disposition,
            TheoryRefinementDisposition,
        ):
            raise ValueError(
                "disposition must be TheoryRefinementDisposition."
            )

        for name, value in (
            ("baseline_score", self.baseline_score),
            ("revised_score", self.revised_score),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0.0 <= value <= 1.0
            ):
                raise ValueError(
                    f"{name} must be a finite number "
                    "between 0 and 1."
                )

        if (
            isinstance(self.improvement, bool)
            or not isinstance(
                self.improvement,
                (int, float),
            )
            or not math.isfinite(self.improvement)
            or not -1.0 <= self.improvement <= 1.0
        ):
            raise ValueError(
                "improvement must be a finite number "
                "between -1 and 1."
            )

        expected_improvement = (
            self.revised_score
            - self.baseline_score
        )

        if not math.isclose(
            self.improvement,
            expected_improvement,
            rel_tol=1e-12,
            abs_tol=1e-12,
        ):
            raise ValueError(
                "improvement must equal "
                "revised_score - baseline_score."
            )

        if not self.reasons:
            raise ValueError(
                "evolution record must contain reasons."
            )


@dataclass(frozen=True)
class TheoryRefinementResult:
    parent_theory_id: str
    targets: Tuple[TheoryRefinementTarget, ...]
    revisions: Tuple[TheoryRevisionCandidate, ...]
    evolution_records: Tuple[TheoryEvolutionRecord, ...]
    recommended_revision_id: str | None
