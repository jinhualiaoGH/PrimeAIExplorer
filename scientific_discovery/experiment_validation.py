from __future__ import annotations

from kernel.exceptions import ValidationError

from .hypothesis_contracts import (
    HypothesisCompetitionResult,
    HypothesisGenerationResult,
    ScientificHypothesis,
)


def validate_experiment_design_inputs(
    *,
    generation: HypothesisGenerationResult,
    competition: HypothesisCompetitionResult,
) -> dict[str, ScientificHypothesis]:
    if not isinstance(generation, HypothesisGenerationResult):
        raise ValidationError(
            "generation must be HypothesisGenerationResult."
        )
    if not isinstance(competition, HypothesisCompetitionResult):
        raise ValidationError(
            "competition must be HypothesisCompetitionResult."
        )

    if competition.program_id != generation.program_id:
        raise ValidationError(
            "competition program ID mismatch."
        )
    if competition.program_sha256 != generation.program_sha256:
        raise ValidationError(
            "competition program SHA mismatch."
        )
    if competition.generation_sha256 != generation.generation_sha256:
        raise ValidationError(
            "competition generation SHA mismatch."
        )

    hypotheses = {
        item.hypothesis_sha256: item
        for item in generation.hypotheses
    }

    competition_hashes = {
        item.hypothesis_sha256
        for item in competition.records
    }

    if not competition_hashes.issubset(set(hypotheses)):
        raise ValidationError(
            "competition references unknown hypotheses."
        )

    if len(hypotheses) < 2:
        raise ValidationError(
            "experiment design requires at least two competing hypotheses."
        )

    return hypotheses
