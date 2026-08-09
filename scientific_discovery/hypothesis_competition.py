from __future__ import annotations

from collections import defaultdict

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .hypothesis_contracts import (
    HypothesisCompetitionDecision,
    HypothesisCompetitionPolicy,
    HypothesisCompetitionResult,
    HypothesisEvaluationRecord,
    HypothesisEvidenceLink,
    HypothesisGenerationResult,
    ScientificHypothesis,
)
from .hypothesis_validation import validate_competition_inputs


class ScientificHypothesisCompetitor:
    def compete(
        self,
        *,
        generation: HypothesisGenerationResult,
        hypotheses: tuple[ScientificHypothesis, ...],
        evidence_links: tuple[HypothesisEvidenceLink, ...],
        policy: HypothesisCompetitionPolicy | None = None,
        competition_id: str | None = None,
    ) -> HypothesisCompetitionResult:
        hypotheses = tuple(hypotheses)
        evidence_links = tuple(evidence_links)

        hypothesis_map = validate_competition_inputs(
            generation=generation,
            hypotheses=hypotheses,
            evidence_links=evidence_links,
        )

        policy = (
            HypothesisCompetitionPolicy()
            if policy is None
            else policy
        )
        if not isinstance(policy, HypothesisCompetitionPolicy):
            raise ValidationError(
                "policy must be HypothesisCompetitionPolicy."
            )

        links_by_hypothesis = defaultdict(list)
        for link in evidence_links:
            links_by_hypothesis[link.hypothesis_sha256].append(link)

        scored = []

        for hypothesis_sha256 in sorted(hypothesis_map):
            hypothesis = hypothesis_map[hypothesis_sha256]
            links = tuple(
                links_by_hypothesis.get(hypothesis_sha256, ())
            )

            if links:
                reliability_total = sum(
                    item.reliability
                    for item in links
                )
                if reliability_total > 0.0:
                    signed_support = (
                        sum(
                            item.support * item.reliability
                            for item in links
                        )
                        / reliability_total
                    )
                else:
                    signed_support = 0.0
            else:
                signed_support = 0.0

            evidence_score = (signed_support + 1.0) / 2.0

            competition_score = (
                evidence_score * policy.evidence_weight
                + hypothesis.prior_plausibility
                * policy.prior_weight
            )
            competition_score = min(
                1.0,
                max(0.0, float(competition_score)),
            )

            if competition_score >= policy.support_threshold:
                decision = HypothesisCompetitionDecision.SUPPORT
            elif competition_score < policy.reject_threshold:
                decision = HypothesisCompetitionDecision.REJECT
            else:
                decision = HypothesisCompetitionDecision.HOLD

            scored.append(
                (
                    hypothesis,
                    evidence_score,
                    competition_score,
                    decision,
                )
            )

        scored.sort(
            key=lambda item: (
                -item[2],
                item[0].hypothesis_sha256,
            )
        )

        records = tuple(
            HypothesisEvaluationRecord(
                hypothesis_id=hypothesis.hypothesis_id,
                hypothesis_sha256=hypothesis.hypothesis_sha256,
                evidence_score=evidence_score,
                competition_score=competition_score,
                decision=decision,
                rank=rank,
            )
            for rank, (
                hypothesis,
                evidence_score,
                competition_score,
                decision,
            ) in enumerate(scored, start=1)
        )

        resolved_competition_id = (
            competition_id.strip()
            if isinstance(competition_id, str)
            and competition_id.strip()
            else (
                "HYPOTHESIS-COMPETITION-"
                + sha256_json(
                    {
                        "schema_version": "m4.0",
                        "generation_sha256":
                            generation.generation_sha256,
                        "policy_sha256": policy.policy_sha256,
                        "evidence_link_sha256s": sorted(
                            item.link_sha256
                            for item in evidence_links
                        ),
                        "record_sha256s": [
                            item.evaluation_sha256
                            for item in records
                        ],
                    }
                )[:20].upper()
            )
        )

        return HypothesisCompetitionResult(
            competition_id=resolved_competition_id,
            program_id=generation.program_id,
            program_sha256=generation.program_sha256,
            generation_sha256=generation.generation_sha256,
            policy_sha256=policy.policy_sha256,
            evidence_link_sha256s=tuple(
                item.link_sha256
                for item in evidence_links
            ),
            records=records,
        )
