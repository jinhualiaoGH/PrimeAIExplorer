from __future__ import annotations

from typing import Iterable

from kernel.exceptions import ValidationError

from .hypothesis_contracts import (
    EvidenceAssessment,
    EvidencePolarity,
    EvidenceRecord,
    HypothesisStatus,
    ScientificHypothesis,
)


def assess_evidence(
    hypothesis: ScientificHypothesis,
    evidence: Iterable[EvidenceRecord],
    *,
    minimum_total_strength: float = 0.25,
    decisive_margin: float = 0.15,
) -> EvidenceAssessment:
    if not isinstance(hypothesis, ScientificHypothesis):
        raise ValidationError(
            "hypothesis must be ScientificHypothesis."
        )

    minimum_total_strength = float(minimum_total_strength)
    decisive_margin = float(decisive_margin)

    if minimum_total_strength < 0:
        raise ValidationError(
            "minimum_total_strength cannot be negative."
        )
    if decisive_margin < 0:
        raise ValidationError(
            "decisive_margin cannot be negative."
        )

    records = tuple(evidence)
    if any(not isinstance(item, EvidenceRecord) for item in records):
        raise ValidationError(
            "evidence must contain EvidenceRecord values."
        )

    ids = [item.evidence_id for item in records]
    if len(ids) != len(set(ids)):
        raise ValidationError(
            "evidence IDs must be unique."
        )

    for item in records:
        if item.hypothesis_id != hypothesis.hypothesis_id:
            raise ValidationError(
                "evidence hypothesis ID mismatch."
            )

    support = sum(
        item.strength
        for item in records
        if item.polarity == EvidencePolarity.SUPPORTS
    )
    contradiction = sum(
        item.strength
        for item in records
        if item.polarity == EvidencePolarity.CONTRADICTS
    )
    neutral = sum(
        item.strength
        for item in records
        if item.polarity == EvidencePolarity.NEUTRAL
    )

    total_decisive = support + contradiction

    if total_decisive < minimum_total_strength:
        status = HypothesisStatus.INSUFFICIENT
    elif support > 0 and contradiction > 0:
        if support - contradiction >= decisive_margin:
            status = HypothesisStatus.SUPPORTED
        elif contradiction - support >= decisive_margin:
            status = HypothesisStatus.CONTRADICTED
        else:
            status = HypothesisStatus.MIXED
    elif support > 0:
        status = HypothesisStatus.SUPPORTED
    elif contradiction > 0:
        status = HypothesisStatus.CONTRADICTED
    else:
        status = HypothesisStatus.INSUFFICIENT

    return EvidenceAssessment(
        hypothesis_id=hypothesis.hypothesis_id,
        status=status,
        support_score=float(support),
        contradiction_score=float(contradiction),
        neutral_score=float(neutral),
        evidence_ids=tuple(item.evidence_id for item in records),
    )
