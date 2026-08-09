from __future__ import annotations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .experiment_contracts import (
    ExperimentDesignDecision,
    ExperimentDesignEvaluation,
    ExperimentDesignPolicy,
    ExperimentDesignResult,
    ScientificExperimentDesign,
)
from .hypothesis_contracts import (
    HypothesisCompetitionResult,
    HypothesisGenerationResult,
)


class ExperimentDesignEvaluator:
    def evaluate(
        self,
        *,
        generation: HypothesisGenerationResult,
        competition: HypothesisCompetitionResult,
        designs: tuple[ScientificExperimentDesign, ...],
        policy: ExperimentDesignPolicy | None = None,
        result_id: str | None = None,
    ) -> ExperimentDesignResult:
        designs = tuple(designs)

        if not designs:
            raise ValidationError(
                "experiment design evaluation requires designs."
            )
        if any(
            not isinstance(item, ScientificExperimentDesign)
            for item in designs
        ):
            raise ValidationError(
                "designs must contain ScientificExperimentDesign values."
            )

        policy = (
            ExperimentDesignPolicy()
            if policy is None
            else policy
        )
        if not isinstance(policy, ExperimentDesignPolicy):
            raise ValidationError(
                "policy must be ExperimentDesignPolicy."
            )

        scored = []

        for design in designs:
            if design.generation_sha256 != generation.generation_sha256:
                raise ValidationError(
                    "design generation SHA mismatch."
                )
            if design.competition_sha256 != competition.competition_sha256:
                raise ValidationError(
                    "design competition SHA mismatch."
                )

            discrimination_score = (
                sum(
                    item.discrimination_strength
                    for item in design.discrimination_targets
                )
                / len(design.discrimination_targets)
            )

            information_gain_score = (
                design.expected_information_gain
            )

            estimate = design.resource_estimate

            within_budget = (
                estimate.run_count <= policy.max_run_count
                and estimate.cost_units <= policy.max_cost_units
                and estimate.wall_time_units <= policy.max_wall_time_units
            )

            run_efficiency = min(
                1.0,
                policy.max_run_count / max(
                    1,
                    estimate.run_count,
                ),
            )
            cost_efficiency = (
                1.0
                if policy.max_cost_units == 0.0
                and estimate.cost_units == 0.0
                else min(
                    1.0,
                    policy.max_cost_units / max(
                        1e-12,
                        estimate.cost_units,
                    ),
                )
            )
            wall_efficiency = (
                1.0
                if policy.max_wall_time_units == 0.0
                and estimate.wall_time_units == 0.0
                else min(
                    1.0,
                    policy.max_wall_time_units / max(
                        1e-12,
                        estimate.wall_time_units,
                    ),
                )
            )

            efficiency_score = (
                run_efficiency
                + cost_efficiency
                + wall_efficiency
            ) / 3.0

            if (
                within_budget
                and discrimination_score
                    >= policy.minimum_discrimination_strength
                and information_gain_score
                    >= policy.minimum_information_gain
            ):
                decision = ExperimentDesignDecision.SELECT
            elif (
                discrimination_score
                    < policy.minimum_discrimination_strength
                or information_gain_score
                    < policy.minimum_information_gain
            ):
                decision = ExperimentDesignDecision.REJECT
            else:
                decision = ExperimentDesignDecision.HOLD

            composite = (
                discrimination_score
                + information_gain_score
                + efficiency_score
            ) / 3.0

            scored.append(
                (
                    design,
                    discrimination_score,
                    information_gain_score,
                    efficiency_score,
                    decision,
                    composite,
                )
            )

        scored.sort(
            key=lambda item: (
                -item[5],
                item[0].design_sha256,
            )
        )

        evaluations = tuple(
            ExperimentDesignEvaluation(
                design_id=design.design_id,
                design_sha256=design.design_sha256,
                discrimination_score=discrimination_score,
                information_gain_score=information_gain_score,
                efficiency_score=efficiency_score,
                decision=decision,
                rank=rank,
            )
            for rank, (
                design,
                discrimination_score,
                information_gain_score,
                efficiency_score,
                decision,
                composite,
            ) in enumerate(scored, start=1)
        )

        resolved_result_id = (
            result_id.strip()
            if isinstance(result_id, str)
            and result_id.strip()
            else (
                "EXPERIMENT-DESIGN-RESULT-"
                + sha256_json(
                    {
                        "schema_version": "m5.0",
                        "generation_sha256":
                            generation.generation_sha256,
                        "competition_sha256":
                            competition.competition_sha256,
                        "policy_sha256":
                            policy.policy_sha256,
                        "evaluation_sha256s": [
                            item.evaluation_sha256
                            for item in evaluations
                        ],
                    }
                )[:20].upper()
            )
        )

        return ExperimentDesignResult(
            result_id=resolved_result_id,
            program_id=generation.program_id,
            program_sha256=generation.program_sha256,
            generation_sha256=generation.generation_sha256,
            competition_sha256=competition.competition_sha256,
            policy_sha256=policy.policy_sha256,
            designs=designs,
            evaluations=evaluations,
        )
