from __future__ import annotations

from itertools import combinations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import ScientificTheory, ExplanatoryModel
from .theory_formation_contracts import TheoryFormationResult
from .theory_competition_contracts import (
    ConsistencyState,
    TheoryCompetitionDisposition,
    TheoryCompetitionPolicy,
    TheoryCompetitionResult,
    TheoryCompetitionScore,
    TheoryConsistencyAssessment,
)


class TheoryCompetitionEngine:
    def compete(
        self,
        *,
        formation_result: TheoryFormationResult,
        theories: tuple[ScientificTheory, ...],
        models: tuple[ExplanatoryModel, ...],
        policy: TheoryCompetitionPolicy | None = None,
        competition_id: str | None = None,
    ) -> TheoryCompetitionResult:
        if not isinstance(formation_result, TheoryFormationResult):
            raise ValidationError(
                "formation_result must be TheoryFormationResult."
            )

        theories = tuple(theories)
        models = tuple(models)

        if len(theories) < 2:
            raise ValidationError(
                "theory competition requires at least two theories."
            )
        if any(not isinstance(x, ScientificTheory) for x in theories):
            raise ValidationError(
                "theories must contain ScientificTheory values."
            )
        if any(not isinstance(x, ExplanatoryModel) for x in models):
            raise ValidationError(
                "models must contain ExplanatoryModel values."
            )

        policy = TheoryCompetitionPolicy() if policy is None else policy
        if not isinstance(policy, TheoryCompetitionPolicy):
            raise ValidationError(
                "policy must be TheoryCompetitionPolicy."
            )

        theory_by_sha = {x.theory_sha256: x for x in theories}
        model_by_theory = {x.theory_sha256: x for x in models}

        candidate_theory_hashes = {
            x.theory_sha256
            for x in formation_result.candidates
        }
        if set(theory_by_sha) != candidate_theory_hashes:
            raise ValidationError(
                "theory set must match formation-result candidate theories."
            )
        if set(model_by_theory) != candidate_theory_hashes:
            raise ValidationError(
                "model set must match formation-result candidate theories."
            )

        assessments = tuple(
            self._assess_pair(left, right)
            for left, right in combinations(
                sorted(theories, key=lambda x: x.theory_sha256),
                2,
            )
        )

        raw = []
        for theory in sorted(theories, key=lambda x: x.theory_sha256):
            model = model_by_theory[theory.theory_sha256]
            candidate = next(
                x for x in formation_result.candidates
                if x.theory_sha256 == theory.theory_sha256
            )

            coverage = candidate.explanatory_coverage
            support = self._support(theory)
            parsimony = model.parsimony
            distinctiveness = self._prediction_distinctiveness(
                theory=theory,
                theories=theories,
            )
            falsifiability = self._falsifiability(theory)
            provenance_independence = self._provenance_independence(
                theory=theory,
                theories=theories,
            )
            contradiction = self._contradiction_penalty(
                theory_sha256=theory.theory_sha256,
                assessments=assessments,
                policy=policy,
            )

            score = (
                policy.weight_coverage * coverage
                + policy.weight_support * support
                + policy.weight_parsimony * parsimony
                + policy.weight_prediction_distinctiveness * distinctiveness
                + policy.weight_falsifiability * falsifiability
                + policy.weight_provenance_independence * provenance_independence
            )
            score = max(0.0, min(1.0, score - contradiction))

            disposition = TheoryCompetitionDisposition.COMPETITIVE
            if falsifiability < policy.minimum_falsifiability:
                disposition = (
                    TheoryCompetitionDisposition.REJECTED_UNFALSIFIABLE
                )
            elif (
                policy.rejection_on_contradiction
                and any(
                    assessment.state
                    is ConsistencyState.CONTRADICTORY
                    and theory.theory_sha256 in (
                        assessment.left_theory_sha256,
                        assessment.right_theory_sha256,
                    )
                    for assessment in assessments
                )
            ):
                disposition = (
                    TheoryCompetitionDisposition.REJECTED_INCONSISTENT
                )

            raw.append((
                theory,
                coverage,
                support,
                parsimony,
                distinctiveness,
                falsifiability,
                provenance_independence,
                contradiction,
                score,
                disposition,
            ))

        eligible = [
            item for item in raw
            if item[-1]
            not in (
                TheoryCompetitionDisposition.REJECTED_UNFALSIFIABLE,
                TheoryCompetitionDisposition.REJECTED_INCONSISTENT,
            )
        ]
        if eligible:
            leader_sha = sorted(
                eligible,
                key=lambda x: (-x[-2], x[0].theory_sha256),
            )[0][0].theory_sha256
        else:
            leader_sha = None

        scores = []
        for item in raw:
            (
                theory,
                coverage,
                support,
                parsimony,
                distinctiveness,
                falsifiability,
                provenance_independence,
                contradiction,
                score,
                disposition,
            ) = item

            if theory.theory_sha256 == leader_sha:
                disposition = TheoryCompetitionDisposition.LEADING
            elif disposition is TheoryCompetitionDisposition.COMPETITIVE:
                disposition = (
                    TheoryCompetitionDisposition.COMPETITIVE
                    if score >= 0.50
                    else TheoryCompetitionDisposition.WEAK
                )

            scores.append(TheoryCompetitionScore(
                theory.theory_sha256,
                coverage,
                support,
                parsimony,
                distinctiveness,
                falsifiability,
                provenance_independence,
                contradiction,
                score,
                disposition,
            ))

        resolved_id = (
            competition_id.strip()
            if isinstance(competition_id, str)
            and competition_id.strip()
            else "N4-COMPETITION-" + sha256_json({
                "formation_result_sha256":
                    formation_result.result_sha256,
                "policy_sha256": policy.policy_sha256,
            })[:20].upper()
        )

        return TheoryCompetitionResult(
            resolved_id,
            formation_result.result_sha256,
            policy.policy_sha256,
            tuple(scores),
            assessments,
        )

    def _support(self, theory):
        if not theory.evidence_links:
            return 0.0
        values = [
            0.5 * link.strength + 0.5 * link.reliability
            for link in theory.evidence_links
        ]
        return max(0.0, min(1.0, sum(values) / len(values)))

    def _prediction_distinctiveness(self, *, theory, theories):
        mine = {
            prediction.metric_id
            for prediction in theory.predictions
        }
        others = {
            prediction.metric_id
            for other in theories
            if other.theory_sha256 != theory.theory_sha256
            for prediction in other.predictions
        }
        if not mine:
            return 0.0
        unique = mine - others
        return len(unique) / len(mine)

    def _falsifiability(self, theory):
        if not theory.predictions:
            return 0.0
        valid = [
            1.0
            for prediction in theory.predictions
            if (
                isinstance(
                    prediction.falsification_condition,
                    str,
                )
                and prediction.falsification_condition.strip()
            )
        ]
        return len(valid) / len(theory.predictions)

    def _provenance_independence(self, *, theory, theories):
        mine = set(
            theory.provenance.discovery_artifact_sha256s
        )
        if not mine:
            return 0.0
        overlaps = []
        for other in theories:
            if other.theory_sha256 == theory.theory_sha256:
                continue
            theirs = set(
                other.provenance.discovery_artifact_sha256s
            )
            union = mine | theirs
            overlaps.append(
                len(mine & theirs) / len(union)
                if union
                else 0.0
            )
        if not overlaps:
            return 1.0
        return max(
            0.0,
            min(1.0, 1.0 - max(overlaps)),
        )

    def _assess_pair(self, left, right):
        left_predictions = {
            x.metric_id
            for x in left.predictions
        }
        right_predictions = {
            x.metric_id
            for x in right.predictions
        }
        shared_metrics = tuple(
            sorted(left_predictions & right_predictions)
        )

        left_mechanisms = {
            x.statement
            for x in left.mechanisms
        }
        right_mechanisms = {
            x.statement
            for x in right.mechanisms
        }

        left_sources = set(
            left.provenance.discovery_artifact_sha256s
        )
        right_sources = set(
            right.provenance.discovery_artifact_sha256s
        )

        source_union = left_sources | right_sources
        overlap = (
            len(left_sources & right_sources)
            / len(source_union)
            if source_union
            else 0.0
        )

        if shared_metrics and left_mechanisms.isdisjoint(right_mechanisms):
            state = ConsistencyState.TENSION
            contradiction = 0.35
        else:
            state = ConsistencyState.CONSISTENT
            contradiction = 0.0

        seed = {
            "left": left.theory_sha256,
            "right": right.theory_sha256,
            "state": state.value,
        }

        return TheoryConsistencyAssessment(
            "N4-CONSISTENCY-" + sha256_json(seed)[:20].upper(),
            left.theory_sha256,
            right.theory_sha256,
            state,
            overlap,
            contradiction,
            shared_metrics,
        )

    def _contradiction_penalty(
        self,
        *,
        theory_sha256,
        assessments,
        policy,
    ):
        strengths = [
            assessment.contradiction_strength
            for assessment in assessments
            if theory_sha256 in (
                assessment.left_theory_sha256,
                assessment.right_theory_sha256,
            )
        ]
        if not strengths:
            return 0.0
        return min(
            policy.contradiction_penalty,
            max(strengths),
        )
