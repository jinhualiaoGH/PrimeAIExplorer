from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .contracts import DiscoveryCandidateBatch
from .evaluation_contracts import (
    CandidateEvaluationDecision,
    CandidateEvaluationPolicy,
    CandidateEvaluationRecord,
    CandidateRankingResult,
)
from .evaluation_validation import validate_evaluation_input


class ScientificDiscoveryCandidateEvaluator:
    def evaluate(
        self,
        *,
        batch: DiscoveryCandidateBatch,
        policy: CandidateEvaluationPolicy | None = None,
        ranking_id: str | None = None,
    ) -> CandidateRankingResult:
        validate_evaluation_input(batch)

        policy = (
            CandidateEvaluationPolicy()
            if policy is None
            else policy
        )

        if not isinstance(policy, CandidateEvaluationPolicy):
            raise ValidationError(
                "policy must be CandidateEvaluationPolicy."
            )

        scored = []

        for candidate in batch.candidates:
            mean_signal_strength = (
                sum(item.strength for item in candidate.signals)
                / len(candidate.signals)
            )

            score = (
                candidate.salience * policy.salience_weight
                + candidate.novelty * policy.novelty_weight
                + candidate.reproducibility * policy.reproducibility_weight
                + mean_signal_strength * policy.signal_strength_weight
            )

            # Numeric round-off must not alter decision semantics.
            score = min(1.0, max(0.0, float(score)))

            if score >= policy.promote_threshold:
                decision = CandidateEvaluationDecision.PROMOTE
            elif score < policy.reject_threshold:
                decision = CandidateEvaluationDecision.REJECT
            else:
                decision = CandidateEvaluationDecision.HOLD

            scored.append(
                (
                    candidate,
                    mean_signal_strength,
                    score,
                    decision,
                )
            )

        # Primary key: score descending.
        # Secondary key: scientific identity ascending.
        scored.sort(
            key=lambda item: (
                -item[2],
                item[0].candidate_sha256,
            )
        )

        records = tuple(
            CandidateEvaluationRecord(
                candidate_id=candidate.candidate_id,
                candidate_sha256=candidate.candidate_sha256,
                mean_signal_strength=mean_signal_strength,
                score=score,
                decision=decision,
                rank=rank,
            )
            for rank, (
                candidate,
                mean_signal_strength,
                score,
                decision,
            ) in enumerate(scored, start=1)
        )

        resolved_ranking_id = (
            ranking_id.strip()
            if isinstance(ranking_id, str) and ranking_id.strip()
            else (
                "DISCOVERY-RANKING-"
                + sha256_json(
                    {
                        "schema_version": "m3.0",
                        "source_batch_sha256": batch.batch_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "record_sha256s": [
                            item.evaluation_sha256
                            for item in records
                        ],
                    }
                )[:20].upper()
            )
        )

        return CandidateRankingResult(
            ranking_id=resolved_ranking_id,
            program_id=batch.program_id,
            program_sha256=batch.program_sha256,
            source_batch_sha256=batch.batch_sha256,
            policy_sha256=policy.policy_sha256,
            records=records,
        )
