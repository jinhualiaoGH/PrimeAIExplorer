"""Automated theory refinement and evolution engine."""

from __future__ import annotations

import hashlib

from .theory_refinement_contracts import (
    TheoryEvolutionRecord,
    TheoryRefinementDisposition,
    TheoryRefinementPolicy,
    TheoryRefinementResult,
    TheoryRefinementTarget,
    TheoryRevisionCandidate,
)


class TheoryRefinementEngine:
    """Evaluate controlled revisions of an existing theory."""

    @staticmethod
    def _score(
        *,
        explanatory_score: float,
        consistency_score: float,
        falsifiability_score: float,
        complexity_score: float,
        policy: TheoryRefinementPolicy,
    ) -> float:
        scientific_quality = (
            explanatory_score
            + consistency_score
            + falsifiability_score
        ) / 3.0

        penalty = (
            policy.complexity_penalty
            * complexity_score
        )

        return max(
            0.0,
            min(
                1.0,
                scientific_quality - penalty,
            ),
        )

    @staticmethod
    def _evolution_id(
        parent_theory_id: str,
        revision_id: str,
    ) -> str:
        digest = hashlib.sha256(
            (
                parent_theory_id
                + "|"
                + revision_id
            ).encode("utf-8")
        ).hexdigest()[:20].upper()

        return f"N5-EVOLUTION-{digest}"

    def refine(
        self,
        *,
        parent_theory_id: str,
        baseline_explanatory_score: float,
        baseline_consistency_score: float,
        baseline_falsifiability_score: float,
        baseline_complexity_score: float,
        targets: tuple[TheoryRefinementTarget, ...],
        revisions: tuple[TheoryRevisionCandidate, ...],
        policy: TheoryRefinementPolicy | None = None,
    ) -> TheoryRefinementResult:

        policy = policy or TheoryRefinementPolicy()

        if not parent_theory_id:
            raise ValueError(
                "parent_theory_id must be non-empty."
            )

        baseline_score = self._score(
            explanatory_score=baseline_explanatory_score,
            consistency_score=baseline_consistency_score,
            falsifiability_score=baseline_falsifiability_score,
            complexity_score=baseline_complexity_score,
            policy=policy,
        )

        records: list[TheoryEvolutionRecord] = []

        target_ids = tuple(
            target.target_id
            for target in targets
        )

        if len(set(target_ids)) != len(target_ids):
            raise ValueError(
                "duplicate refinement target id."
            )

        revision_ids = tuple(
            revision.revision_id
            for revision in revisions
        )

        if len(set(revision_ids)) != len(revision_ids):
            raise ValueError(
                "duplicate revision id."
            )

        known_targets = set(target_ids)

        for revision in revisions:

            if revision.parent_theory_id != parent_theory_id:
                raise ValueError(
                    "revision references a different parent theory."
                )

            if not set(revision.target_ids).issubset(
                known_targets
            ):
                raise ValueError(
                    "revision references unknown refinement target."
                )

            revised_score = self._score(
                explanatory_score=revision.explanatory_score,
                consistency_score=revision.consistency_score,
                falsifiability_score=revision.falsifiability_score,
                complexity_score=revision.complexity_score,
                policy=policy,
            )

            improvement = revised_score - baseline_score

            reasons: list[str] = []

            if (
                policy.preserve_consistency
                and revision.consistency_score
                < baseline_consistency_score
            ):
                disposition = (
                    TheoryRefinementDisposition.DEGRADED
                )
                reasons.append(
                    "revision reduces consistency"
                )

            elif (
                policy.preserve_falsifiability
                and revision.falsifiability_score
                < baseline_falsifiability_score
            ):
                disposition = (
                    TheoryRefinementDisposition.DEGRADED
                )
                reasons.append(
                    "revision reduces falsifiability"
                )

            elif improvement >= policy.minimum_improvement:
                disposition = (
                    TheoryRefinementDisposition.IMPROVED
                )
                reasons.append(
                    "revision exceeds minimum improvement"
                )

            elif improvement >= 0.0:
                disposition = (
                    TheoryRefinementDisposition.NEUTRAL
                )
                reasons.append(
                    "revision does not exceed improvement threshold"
                )

            else:
                disposition = (
                    TheoryRefinementDisposition.DEGRADED
                )
                reasons.append(
                    "revision reduces aggregate scientific score"
                )

            records.append(
                TheoryEvolutionRecord(
                    evolution_id=self._evolution_id(
                        parent_theory_id,
                        revision.revision_id,
                    ),
                    parent_theory_id=parent_theory_id,
                    revision_id=revision.revision_id,
                    disposition=disposition,
                    baseline_score=baseline_score,
                    revised_score=revised_score,
                    improvement=improvement,
                    reasons=tuple(reasons),
                )
            )

        improved = [
            record
            for record in records
            if record.disposition
            is TheoryRefinementDisposition.IMPROVED
        ]

        recommended_revision_id = None

        if improved:
            recommended_revision_id = max(
                improved,
                key=lambda record: (
                    record.revised_score,
                    record.improvement,
                    record.revision_id,
                ),
            ).revision_id

        return TheoryRefinementResult(
            parent_theory_id=parent_theory_id,
            targets=tuple(targets),
            revisions=tuple(revisions),
            evolution_records=tuple(records),
            recommended_revision_id=recommended_revision_id,
        )
