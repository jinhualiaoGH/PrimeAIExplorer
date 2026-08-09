from __future__ import annotations

from itertools import product

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .experiment_contracts import ScientificExperimentDesign
from .execution_contracts_m6 import (
    ExperimentExecutionPlan,
    ExperimentRunSpec,
)


class ScientificExperimentExecutionAdapter:
    def materialize(
        self,
        design: ScientificExperimentDesign,
    ) -> ExperimentExecutionPlan:
        if not isinstance(design, ScientificExperimentDesign):
            raise ValidationError(
                "design must be ScientificExperimentDesign."
            )

        factor_levels = tuple(
            (
                factor.factor_id,
                factor.levels,
            )
            for factor in design.factors
        )

        runs = []

        for replicate in range(
            1,
            design.replication_count + 1,
        ):
            for combination in product(
                *(
                    levels
                    for _, levels in factor_levels
                )
            ):
                assignments = tuple(
                    (
                        factor_levels[index][0],
                        combination[index],
                    )
                    for index in range(len(factor_levels))
                )
                metric_ids = tuple(
                    item.metric_id
                    for item in design.measurements
                )

                seed = {
                    "design_sha256": design.design_sha256,
                    "replicate": replicate,
                    "factor_assignments": assignments,
                    "metric_ids": metric_ids,
                }

                runs.append(
                    ExperimentRunSpec(
                        run_id=(
                            "M6-RUN-"
                            + sha256_json(seed)[:20].upper()
                        ),
                        design_sha256=design.design_sha256,
                        replicate=replicate,
                        factor_assignments=assignments,
                        metric_ids=metric_ids,
                    )
                )

        if len(runs) > design.resource_estimate.run_count * 10:
            raise ValidationError(
                "materialized run count is inconsistent with design resource estimate."
            )

        return ExperimentExecutionPlan(
            plan_id=(
                "M6-PLAN-"
                + design.design_sha256[:20].upper()
            ),
            design_sha256=design.design_sha256,
            runs=tuple(runs),
        )
