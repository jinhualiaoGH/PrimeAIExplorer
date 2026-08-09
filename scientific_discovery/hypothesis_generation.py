from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import (
    DiscoveryCandidateBatch,
    DiscoveryCandidateKind,
)
from .evaluation_contracts import (
    CandidateEvaluationDecision,
    CandidateRankingResult,
)
from .hypothesis_contracts import (
    HypothesisExpectedRelation,
    HypothesisGenerationPolicy,
    HypothesisGenerationResult,
    HypothesisPrediction,
    ScientificHypothesis,
    ScientificHypothesisKind,
)
from .hypothesis_validation import validate_generation_inputs


def _candidate_metric(candidate) -> str:
    if candidate.signals:
        return candidate.signals[0].metric_id
    return "candidate_metric"


def _structural_relation(kind: DiscoveryCandidateKind):
    mapping = {
        DiscoveryCandidateKind.PATTERN:
            HypothesisExpectedRelation.REPLICATE,
        DiscoveryCandidateKind.ANOMALY:
            HypothesisExpectedRelation.REPLICATE,
        DiscoveryCandidateKind.REGIME:
            HypothesisExpectedRelation.SHIFT,
        DiscoveryCandidateKind.RELATIONSHIP:
            HypothesisExpectedRelation.REPLICATE,
        DiscoveryCandidateKind.INVARIANT:
            HypothesisExpectedRelation.STABLE,
        DiscoveryCandidateKind.PREDICTIVE_SIGNAL:
            HypothesisExpectedRelation.REPLICATE,
    }
    return mapping[kind]


class AutomatedHypothesisGenerator:
    def generate(
        self,
        *,
        batch: DiscoveryCandidateBatch,
        ranking: CandidateRankingResult,
        policy: HypothesisGenerationPolicy | None = None,
        generation_id: str | None = None,
    ) -> HypothesisGenerationResult:
        candidates = validate_generation_inputs(
            batch=batch,
            ranking=ranking,
        )

        policy = (
            HypothesisGenerationPolicy()
            if policy is None
            else policy
        )

        if not isinstance(policy, HypothesisGenerationPolicy):
            raise ValidationError(
                "policy must be HypothesisGenerationPolicy."
            )

        eligible_records = tuple(
            item
            for item in ranking.records
            if (
                item.decision
                is CandidateEvaluationDecision.PROMOTE
                and item.score >= policy.minimum_candidate_score
            )
        )

        if not eligible_records:
            raise ValidationError(
                "no promoted candidates satisfy hypothesis generation policy."
            )

        hypotheses = []

        for record in eligible_records:
            candidate = candidates[record.candidate_sha256]
            metric_id = _candidate_metric(candidate)

            structural_prediction = HypothesisPrediction(
                prediction_id=(
                    "PRED-STRUCT-"
                    + candidate.candidate_sha256[:16].upper()
                ),
                metric_id=metric_id,
                statement=(
                    "The candidate structure should reproduce "
                    "under an independent scientific observation."
                ),
                expected_relation=_structural_relation(candidate.kind),
                discriminating_power=0.90,
            )

            structural_seed = {
                "schema_version": "m4.0",
                "candidate_sha256": candidate.candidate_sha256,
                "kind": ScientificHypothesisKind.STRUCTURAL.value,
                "prediction_sha256":
                    structural_prediction.prediction_sha256,
                "policy_sha256": policy.policy_sha256,
            }

            hypotheses.append(
                ScientificHypothesis(
                    hypothesis_id=(
                        "HYP-STRUCT-"
                        + sha256_json(structural_seed)[:20].upper()
                    ),
                    source_candidate_sha256=
                        candidate.candidate_sha256,
                    kind=ScientificHypothesisKind.STRUCTURAL,
                    statement=(
                        "The promoted discovery candidate reflects "
                        "a persistent scientific structure."
                    ),
                    rationale=(
                        "The candidate passed M3 promotion and should "
                        "therefore be tested for independent replication."
                    ),
                    predictions=(structural_prediction,),
                    prior_plausibility=policy.structural_prior,
                )
            )

            if policy.include_null_alternative:
                null_prediction = HypothesisPrediction(
                    prediction_id=(
                        "PRED-NULL-"
                        + candidate.candidate_sha256[:16].upper()
                    ),
                    metric_id=metric_id,
                    statement=(
                        "The candidate effect should disappear or "
                        "return to its reference behavior under replication."
                    ),
                    expected_relation=HypothesisExpectedRelation.DISAPPEAR,
                    discriminating_power=0.85,
                )
                null_seed = {
                    "schema_version": "m4.0",
                    "candidate_sha256": candidate.candidate_sha256,
                    "kind": ScientificHypothesisKind.NULL.value,
                    "prediction_sha256":
                        null_prediction.prediction_sha256,
                    "policy_sha256": policy.policy_sha256,
                }
                hypotheses.append(
                    ScientificHypothesis(
                        hypothesis_id=(
                            "HYP-NULL-"
                            + sha256_json(null_seed)[:20].upper()
                        ),
                        source_candidate_sha256=
                            candidate.candidate_sha256,
                        kind=ScientificHypothesisKind.NULL,
                        statement=(
                            "The promoted discovery candidate is "
                            "consistent with stochastic or baseline behavior."
                        ),
                        rationale=(
                            "A competing null explanation is required "
                            "before stronger scientific interpretation."
                        ),
                        predictions=(null_prediction,),
                        prior_plausibility=policy.null_prior,
                    )
                )

            if policy.include_artifact_alternative:
                artifact_prediction = HypothesisPrediction(
                    prediction_id=(
                        "PRED-ARTIFACT-"
                        + candidate.candidate_sha256[:16].upper()
                    ),
                    metric_id=metric_id,
                    statement=(
                        "The candidate effect should weaken when the "
                        "measurement or processing pathway is independently varied."
                    ),
                    expected_relation=HypothesisExpectedRelation.DECREASE,
                    discriminating_power=0.80,
                )
                artifact_seed = {
                    "schema_version": "m4.0",
                    "candidate_sha256": candidate.candidate_sha256,
                    "kind": ScientificHypothesisKind.ARTIFACT.value,
                    "prediction_sha256":
                        artifact_prediction.prediction_sha256,
                    "policy_sha256": policy.policy_sha256,
                }
                hypotheses.append(
                    ScientificHypothesis(
                        hypothesis_id=(
                            "HYP-ARTIFACT-"
                            + sha256_json(artifact_seed)[:20].upper()
                        ),
                        source_candidate_sha256=
                            candidate.candidate_sha256,
                        kind=ScientificHypothesisKind.ARTIFACT,
                        statement=(
                            "The promoted discovery candidate may be "
                            "introduced by measurement or processing artifacts."
                        ),
                        rationale=(
                            "Scientific competition requires testing "
                            "whether the observation depends on its pipeline."
                        ),
                        predictions=(artifact_prediction,),
                        prior_plausibility=policy.artifact_prior,
                    )
                )

        resolved_generation_id = (
            generation_id.strip()
            if isinstance(generation_id, str)
            and generation_id.strip()
            else (
                "HYPOTHESIS-GENERATION-"
                + sha256_json(
                    {
                        "schema_version": "m4.0",
                        "source_batch_sha256": batch.batch_sha256,
                        "source_ranking_sha256":
                            ranking.ranking_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "hypothesis_sha256s": sorted(
                            item.hypothesis_sha256
                            for item in hypotheses
                        ),
                    }
                )[:20].upper()
            )
        )

        return HypothesisGenerationResult(
            generation_id=resolved_generation_id,
            program_id=batch.program_id,
            program_sha256=batch.program_sha256,
            source_batch_sha256=batch.batch_sha256,
            source_ranking_sha256=ranking.ranking_sha256,
            policy_sha256=policy.policy_sha256,
            hypotheses=tuple(hypotheses),
        )
