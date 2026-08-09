from __future__ import annotations

from itertools import combinations

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .experiment_contracts import (
    ExperimentalControl,
    ExperimentalControlKind,
    ExperimentalFactor,
    ExperimentalFactorRole,
    ExperimentalMeasurement,
    ExperimentDesignPolicy,
    ExperimentResourceEstimate,
    HypothesisDiscriminationTarget,
    MeasurementDirection,
    ScientificExperimentDesign,
)
from .hypothesis_contracts import (
    HypothesisExpectedRelation,
    HypothesisGenerationResult,
    HypothesisCompetitionResult,
    ScientificHypothesis,
)
from .experiment_validation import validate_experiment_design_inputs


_DIRECTION_MAP = {
    HypothesisExpectedRelation.INCREASE:
        MeasurementDirection.INCREASE,
    HypothesisExpectedRelation.DECREASE:
        MeasurementDirection.DECREASE,
    HypothesisExpectedRelation.STABLE:
        MeasurementDirection.STABLE,
    HypothesisExpectedRelation.SHIFT:
        MeasurementDirection.SHIFT,
    HypothesisExpectedRelation.DISAPPEAR:
        MeasurementDirection.DISAPPEAR,
    HypothesisExpectedRelation.REPLICATE:
        MeasurementDirection.REPLICATE,
}


class AutomatedExperimentDesigner:
    def design(
        self,
        *,
        generation: HypothesisGenerationResult,
        competition: HypothesisCompetitionResult,
        policy: ExperimentDesignPolicy | None = None,
    ) -> tuple[ScientificExperimentDesign, ...]:
        hypotheses = validate_experiment_design_inputs(
            generation=generation,
            competition=competition,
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

        ordered_hypotheses = tuple(
            hypotheses[item.hypothesis_sha256]
            for item in competition.records
            if item.hypothesis_sha256 in hypotheses
        )

        designs = []

        for left, right in combinations(ordered_hypotheses, 2):
            left_predictions = tuple(left.predictions)
            right_predictions = tuple(right.predictions)

            pair_prediction_hashes = tuple(
                sorted(
                    {
                        item.prediction_sha256
                        for item in left_predictions + right_predictions
                    }
                )
            )

            mean_discriminating_power = (
                sum(
                    item.discriminating_power
                    for item in left_predictions + right_predictions
                )
                / len(left_predictions + right_predictions)
            )

            if (
                mean_discriminating_power
                < policy.minimum_discrimination_strength
            ):
                continue

            metric_ids = tuple(
                sorted(
                    {
                        item.metric_id
                        for item in left_predictions + right_predictions
                    }
                )
            )

            factors = (
                ExperimentalFactor(
                    factor_id="FACTOR-HYPOTHESIS-CONDITION",
                    name="hypothesis discrimination condition",
                    role=ExperimentalFactorRole.INDEPENDENT,
                    levels=(
                        left.kind.value,
                        right.kind.value,
                    ),
                ),
                ExperimentalFactor(
                    factor_id="FACTOR-REPLICATION",
                    name="replication",
                    role=ExperimentalFactorRole.BLOCKING,
                    levels=tuple(
                        f"replicate-{index}"
                        for index in range(
                            1,
                            policy.default_replication_count + 1,
                        )
                    ),
                ),
            )

            controls = (
                ExperimentalControl(
                    control_id="CONTROL-BASELINE",
                    kind=ExperimentalControlKind.BASELINE,
                    description=(
                        "Reference-condition baseline used to distinguish "
                        "hypothesis-specific behavior from ordinary behavior."
                    ),
                ),
                ExperimentalControl(
                    control_id="CONTROL-PROCESS",
                    kind=ExperimentalControlKind.PROCESS,
                    description=(
                        "Independent processing-pathway control for "
                        "detecting pipeline artifacts."
                    ),
                ),
            )

            measurements = tuple(
                ExperimentalMeasurement(
                    measurement_id=(
                        "MEAS-"
                        + sha256_json(
                            {
                                "metric_id": metric_id,
                                "left": left.hypothesis_sha256,
                                "right": right.hypothesis_sha256,
                            }
                        )[:16].upper()
                    ),
                    metric_id=metric_id,
                    expected_direction=(
                        _DIRECTION_MAP[
                            left_predictions[0].expected_relation
                        ]
                    ),
                    minimum_effect=0.0,
                    description=(
                        "Measurement selected from competing "
                        "hypothesis predictions."
                    ),
                )
                for metric_id in metric_ids
            )

            target = HypothesisDiscriminationTarget(
                target_id=(
                    "DISC-"
                    + sha256_json(
                        {
                            "left": left.hypothesis_sha256,
                            "right": right.hypothesis_sha256,
                            "predictions": pair_prediction_hashes,
                        }
                    )[:20].upper()
                ),
                left_hypothesis_sha256=left.hypothesis_sha256,
                right_hypothesis_sha256=right.hypothesis_sha256,
                prediction_sha256s=pair_prediction_hashes,
                discrimination_strength=mean_discriminating_power,
            )

            run_count = (
                policy.default_replication_count
                * max(2, len(factors[0].levels))
            )

            cost_units = float(run_count * max(1, len(measurements)))
            wall_time_units = float(
                max(1, policy.default_replication_count)
            )

            estimate = ExperimentResourceEstimate(
                run_count=run_count,
                cost_units=cost_units,
                wall_time_units=wall_time_units,
            )

            information_gain = min(
                1.0,
                max(
                    0.0,
                    (
                        mean_discriminating_power
                        + len(metric_ids) / (len(metric_ids) + 1.0)
                    )
                    / 2.0,
                ),
            )

            if information_gain < policy.minimum_information_gain:
                continue

            design_seed = {
                "schema_version": "m5.0",
                "generation_sha256": generation.generation_sha256,
                "competition_sha256": competition.competition_sha256,
                "target": target.to_dict(),
                "policy_sha256": policy.policy_sha256,
            }

            designs.append(
                ScientificExperimentDesign(
                    design_id=(
                        "EXPERIMENT-DESIGN-"
                        + sha256_json(design_seed)[:20].upper()
                    ),
                    generation_sha256=
                        generation.generation_sha256,
                    competition_sha256=
                        competition.competition_sha256,
                    factors=factors,
                    controls=controls,
                    measurements=measurements,
                    discrimination_targets=(target,),
                    replication_count=
                        policy.default_replication_count,
                    randomization_required=
                        policy.randomization_required,
                    resource_estimate=estimate,
                    expected_information_gain=information_gain,
                )
            )

        if not designs:
            raise ValidationError(
                "no experiment designs satisfy the design policy."
            )

        return tuple(
            sorted(
                designs,
                key=lambda item: item.design_sha256,
            )
        )
