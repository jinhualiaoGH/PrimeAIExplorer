from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import DiscoveryCandidateBatch
from .evaluation_contracts import (
    CandidateEvaluationDecision,
    CandidateRankingResult,
)
from .hypothesis_contracts import (
    HypothesisEvidenceLink,
    HypothesisGenerationResult,
    ScientificHypothesis,
)


def validate_generation_inputs(
    *,
    batch: DiscoveryCandidateBatch,
    ranking: CandidateRankingResult,
) -> dict[str, object]:
    if not isinstance(batch, DiscoveryCandidateBatch):
        raise ValidationError(
            "batch must be DiscoveryCandidateBatch."
        )
    if not isinstance(ranking, CandidateRankingResult):
        raise ValidationError(
            "ranking must be CandidateRankingResult."
        )

    if ranking.program_id != batch.program_id:
        raise ValidationError(
            "ranking program ID mismatch."
        )
    if ranking.program_sha256 != batch.program_sha256:
        raise ValidationError(
            "ranking program SHA mismatch."
        )
    if ranking.source_batch_sha256 != batch.batch_sha256:
        raise ValidationError(
            "ranking source batch SHA mismatch."
        )

    candidates = {
        item.candidate_sha256: item
        for item in batch.candidates
    }

    ranking_hashes = {
        item.candidate_sha256
        for item in ranking.records
    }

    if ranking_hashes != set(candidates):
        raise ValidationError(
            "ranking does not account for every batch candidate."
        )

    return candidates


def validate_competition_inputs(
    *,
    generation: HypothesisGenerationResult,
    hypotheses: tuple[ScientificHypothesis, ...],
    evidence_links: tuple[HypothesisEvidenceLink, ...],
) -> dict[str, ScientificHypothesis]:
    if not isinstance(generation, HypothesisGenerationResult):
        raise ValidationError(
            "generation must be HypothesisGenerationResult."
        )
    if not hypotheses:
        raise ValidationError(
            "hypothesis competition requires hypotheses."
        )
    if not evidence_links:
        raise ValidationError(
            "hypothesis competition requires evidence links."
        )

    if any(
        not isinstance(item, ScientificHypothesis)
        for item in hypotheses
    ):
        raise ValidationError(
            "hypotheses must contain ScientificHypothesis values."
        )
    if any(
        not isinstance(item, HypothesisEvidenceLink)
        for item in evidence_links
    ):
        raise ValidationError(
            "evidence_links must contain HypothesisEvidenceLink values."
        )

    hypothesis_map = {
        item.hypothesis_sha256: item
        for item in hypotheses
    }

    if len(hypothesis_map) != len(hypotheses):
        raise ValidationError(
            "hypotheses must be scientifically unique."
        )

    if set(hypothesis_map) != {
        item.hypothesis_sha256
        for item in generation.hypotheses
    }:
        raise ValidationError(
            "competition hypotheses do not match generation result."
        )

    unknown = {
        item.hypothesis_sha256
        for item in evidence_links
    } - set(hypothesis_map)

    if unknown:
        raise ValidationError(
            "evidence links reference unknown hypotheses."
        )

    evidence_ids = [item.evidence_id for item in evidence_links]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValidationError(
            "evidence IDs must be unique."
        )

    return hypothesis_map
