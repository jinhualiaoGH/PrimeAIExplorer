from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .evidence_accumulation import AccumulatedHypothesisEvidence
from .hypothesis_contracts import (
    HypothesisCompetitionDecision,
    HypothesisCompetitionPolicy,
    HypothesisCompetitionResult,
    HypothesisGenerationResult,
)
from .hypothesis_competition import ScientificHypothesisCompetitor


class HypothesisEvolutionDisposition(str, Enum):
    STRENGTHENED = "strengthened"
    WEAKENED = "weakened"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True, slots=True)
class HypothesisEvolutionRecord:
    hypothesis_sha256: str
    previous_decision: HypothesisCompetitionDecision | None
    current_decision: HypothesisCompetitionDecision
    previous_score: float | None
    current_score: float
    disposition: HypothesisEvolutionDisposition

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m6.0",
            "hypothesis_sha256": self.hypothesis_sha256,
            "previous_decision": (
                None
                if self.previous_decision is None
                else self.previous_decision.value
            ),
            "current_decision": self.current_decision.value,
            "previous_score": self.previous_score,
            "current_score": self.current_score,
            "disposition": self.disposition.value,
        }

    @property
    def evolution_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class HypothesisEvolutionResult:
    evolution_id: str
    generation_sha256: str
    previous_competition_sha256: str | None
    current_competition: HypothesisCompetitionResult
    records: tuple[HypothesisEvolutionRecord, ...]

    @property
    def evolution_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m6.0",
                "generation_sha256": self.generation_sha256,
                "previous_competition_sha256":
                    self.previous_competition_sha256,
                "current_competition_sha256":
                    self.current_competition.competition_sha256,
                "record_sha256s": [
                    item.evolution_sha256
                    for item in self.records
                ],
            }
        )


class HypothesisEvolutionEngine:
    def evolve(
        self,
        *,
        generation: HypothesisGenerationResult,
        accumulated_evidence: tuple[
            AccumulatedHypothesisEvidence, ...
        ],
        previous_competition: HypothesisCompetitionResult | None = None,
        policy: HypothesisCompetitionPolicy | None = None,
        evolution_id: str | None = None,
    ) -> HypothesisEvolutionResult:
        links = tuple(
            link
            for item in accumulated_evidence
            for link in item.evidence_links
        )
        if not links:
            raise ValidationError(
                "hypothesis evolution requires evidence links."
            )

        competition = ScientificHypothesisCompetitor().compete(
            generation=generation,
            hypotheses=generation.hypotheses,
            evidence_links=links,
            policy=policy,
        )

        previous_by_sha = (
            {}
            if previous_competition is None
            else {
                item.hypothesis_sha256: item
                for item in previous_competition.records
            }
        )

        records = []

        for current in competition.records:
            previous = previous_by_sha.get(
                current.hypothesis_sha256
            )

            if previous is None:
                disposition = (
                    HypothesisEvolutionDisposition.STRENGTHENED
                    if current.decision
                    is HypothesisCompetitionDecision.SUPPORT
                    else HypothesisEvolutionDisposition.WEAKENED
                    if current.decision
                    is HypothesisCompetitionDecision.REJECT
                    else HypothesisEvolutionDisposition.UNRESOLVED
                )
                previous_decision = None
                previous_score = None
            else:
                if current.competition_score > previous.competition_score:
                    disposition = HypothesisEvolutionDisposition.STRENGTHENED
                elif current.competition_score < previous.competition_score:
                    disposition = HypothesisEvolutionDisposition.WEAKENED
                else:
                    disposition = HypothesisEvolutionDisposition.UNRESOLVED
                previous_decision = previous.decision
                previous_score = previous.competition_score

            records.append(
                HypothesisEvolutionRecord(
                    hypothesis_sha256=
                        current.hypothesis_sha256,
                    previous_decision=previous_decision,
                    current_decision=current.decision,
                    previous_score=previous_score,
                    current_score=current.competition_score,
                    disposition=disposition,
                )
            )

        resolved_evolution_id = (
            evolution_id.strip()
            if isinstance(evolution_id, str)
            and evolution_id.strip()
            else (
                "HYPOTHESIS-EVOLUTION-"
                + sha256_json(
                    {
                        "generation_sha256":
                            generation.generation_sha256,
                        "competition_sha256":
                            competition.competition_sha256,
                    }
                )[:20].upper()
            )
        )

        return HypothesisEvolutionResult(
            evolution_id=resolved_evolution_id,
            generation_sha256=generation.generation_sha256,
            previous_competition_sha256=(
                None
                if previous_competition is None
                else previous_competition.competition_sha256
            ),
            current_competition=competition,
            records=tuple(
                sorted(
                    records,
                    key=lambda item: item.hypothesis_sha256,
                )
            ),
        )
