from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .execution_contracts_m6 import (
    ExperimentExecutionResult,
    ExperimentRunStatus,
)
from .hypothesis_contracts import (
    HypothesisEvidenceLink,
    HypothesisGenerationResult,
    ScientificHypothesis,
)


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


@dataclass(frozen=True, slots=True)
class EvidenceAccumulationPolicy:
    minimum_successful_runs: int = 2
    support_scale: float = 1.0

    def __post_init__(self) -> None:
        if (
            isinstance(self.minimum_successful_runs, bool)
            or not isinstance(self.minimum_successful_runs, int)
            or self.minimum_successful_runs < 1
        ):
            raise ValidationError(
                "minimum_successful_runs must be a positive integer."
            )
        if (
            isinstance(self.support_scale, bool)
            or not isinstance(self.support_scale, (int, float))
            or self.support_scale <= 0.0
        ):
            raise ValidationError(
                "support_scale must be positive."
            )
        object.__setattr__(
            self,
            "support_scale",
            float(self.support_scale),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum_successful_runs":
                self.minimum_successful_runs,
            "support_scale": self.support_scale,
        }

    @property
    def policy_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m6.0",
                **self.to_dict(),
            }
        )


@dataclass(frozen=True, slots=True)
class AccumulatedHypothesisEvidence:
    hypothesis_sha256: str
    evidence_links: tuple[HypothesisEvidenceLink, ...]

    def __post_init__(self) -> None:
        links = tuple(
            sorted(
                self.evidence_links,
                key=lambda item: item.link_sha256,
            )
        )
        if not links:
            raise ValidationError(
                "accumulated hypothesis evidence requires links."
            )
        if any(
            item.hypothesis_sha256 != self.hypothesis_sha256
            for item in links
        ):
            raise ValidationError(
                "evidence link hypothesis SHA mismatch."
            )
        object.__setattr__(self, "evidence_links", links)

    @property
    def evidence_sha256(self) -> str:
        return sha256_json(
            {
                "schema_version": "m6.0",
                "hypothesis_sha256": self.hypothesis_sha256,
                "link_sha256s": [
                    item.link_sha256
                    for item in self.evidence_links
                ],
            }
        )


class ScientificEvidenceAccumulator:
    def accumulate(
        self,
        *,
        generation: HypothesisGenerationResult,
        execution: ExperimentExecutionResult,
        policy: EvidenceAccumulationPolicy | None = None,
    ) -> tuple[AccumulatedHypothesisEvidence, ...]:
        policy = (
            EvidenceAccumulationPolicy()
            if policy is None
            else policy
        )
        if not isinstance(policy, EvidenceAccumulationPolicy):
            raise ValidationError(
                "policy must be EvidenceAccumulationPolicy."
            )

        successful = tuple(
            item
            for item in execution.run_results
            if item.status is ExperimentRunStatus.SUCCEEDED
        )

        if len(successful) < policy.minimum_successful_runs:
            raise ValidationError(
                "insufficient successful runs for evidence accumulation."
            )

        observations = tuple(
            observation
            for result in successful
            for observation in result.observations
        )

        if not observations:
            raise ValidationError(
                "successful execution produced no observations."
            )

        by_metric: dict[str, list] = {}
        for observation in observations:
            by_metric.setdefault(
                observation.metric_id,
                [],
            ).append(observation)

        accumulated = []

        for hypothesis in generation.hypotheses:
            links = []

            for prediction in hypothesis.predictions:
                metric_observations = tuple(
                    by_metric.get(prediction.metric_id, ())
                )
                if not metric_observations:
                    continue

                mean_value = (
                    sum(item.value for item in metric_observations)
                    / len(metric_observations)
                )
                mean_reliability = (
                    sum(item.reliability for item in metric_observations)
                    / len(metric_observations)
                )

                raw_support = max(
                    -1.0,
                    min(
                        1.0,
                        mean_value * policy.support_scale,
                    ),
                )

                evidence_sha = sha256_json(
                    {
                        "schema_version": "m6.0",
                        "execution_sha256":
                            execution.execution_sha256,
                        "hypothesis_sha256":
                            hypothesis.hypothesis_sha256,
                        "prediction_sha256":
                            prediction.prediction_sha256,
                        "metric_id": prediction.metric_id,
                        "mean_value": mean_value,
                        "mean_reliability":
                            mean_reliability,
                    }
                )

                links.append(
                    HypothesisEvidenceLink(
                        evidence_id=(
                            "M6-EVIDENCE-"
                            + evidence_sha[:20].upper()
                        ),
                        evidence_sha256=evidence_sha,
                        hypothesis_sha256=
                            hypothesis.hypothesis_sha256,
                        support=raw_support,
                        reliability=mean_reliability,
                    )
                )

            if links:
                accumulated.append(
                    AccumulatedHypothesisEvidence(
                        hypothesis_sha256=
                            hypothesis.hypothesis_sha256,
                        evidence_links=tuple(links),
                    )
                )

        if not accumulated:
            raise ValidationError(
                "no hypothesis evidence could be accumulated."
            )

        return tuple(
            sorted(
                accumulated,
                key=lambda item: item.hypothesis_sha256,
            )
        )
