from __future__ import annotations

import math
import statistics
from typing import Any

from kernel.exceptions import ValidationError

from .contracts import ComparativeStudyDefinition, MetricDirection
from .discovery_contracts import RegimeTransition
from .matrix import ExperimentalMatrix
from .observations import CellMetricObservation


def detect_regime_transitions(
    *,
    study: ComparativeStudyDefinition,
    matrix: ExperimentalMatrix,
    observations: tuple[CellMetricObservation, ...],
    axis_id: str,
    threshold: float,
) -> tuple[RegimeTransition, ...]:
    if threshold < 0:
        raise ValidationError(
            "threshold cannot be negative."
        )

    axis = next(
        (
            candidate
            for candidate in study.axes
            if candidate.axis_id == axis_id
        ),
        None,
    )

    if axis is None:
        raise ValidationError(
            f"unknown study axis: {axis_id}"
        )
    if not axis.ordered:
        raise ValidationError(
            "regime detection requires an ordered study axis."
        )
    if len(axis.values) < 2:
        return ()

    cell_map = {
        cell.cell_id: cell
        for cell in matrix.cells
    }

    metric_direction = {
        metric.metric_id: metric.direction
        for metric in study.metrics
        if metric.direction != MetricDirection.DESCRIPTIVE
    }

    grouped: dict[
        tuple[Any, str, str],
        list[float],
    ] = {}

    for observation in observations:
        cell = cell_map.get(observation.cell_id)
        if cell is None:
            raise ValidationError(
                "observation references an unknown matrix cell."
            )

        if observation.metric_id not in metric_direction:
            continue

        coordinate = cell.coordinate.to_dict()
        if axis_id not in coordinate:
            raise ValidationError(
                "matrix cell is missing requested regime axis."
            )

        axis_value = coordinate[axis_id]
        grouped.setdefault(
            (
                axis_value,
                observation.target_id,
                observation.metric_id,
            ),
            [],
        ).append(observation.value)

    signature_keys = sorted(
        {
            (target_id, metric_id)
            for _, target_id, metric_id in grouped
        }
    )

    if not signature_keys:
        raise ValidationError(
            "no ranked-metric observations available for regime detection."
        )

    raw_signatures: dict[Any, dict[tuple[str, str], float]] = {}

    for axis_value in axis.values:
        signature: dict[tuple[str, str], float] = {}

        for key in signature_keys:
            values = grouped.get(
                (
                    axis_value,
                    key[0],
                    key[1],
                ),
                (),
            )

            if not values:
                raise ValidationError(
                    "regime detection requires a complete target/metric "
                    "signature for each axis value."
                )

            signature[key] = statistics.fmean(values)

        raw_signatures[axis_value] = signature

    means: dict[tuple[str, str], float] = {}
    scales: dict[tuple[str, str], float] = {}

    for key in signature_keys:
        values = [
            raw_signatures[axis_value][key]
            for axis_value in axis.values
        ]
        means[key] = statistics.fmean(values)
        scales[key] = (
            statistics.pstdev(values)
            if len(values) > 1
            else 0.0
        )

    normalized: dict[Any, dict[tuple[str, str], float]] = {}

    for axis_value in axis.values:
        normalized[axis_value] = {}

        for key in signature_keys:
            scale = scales[key]
            value = raw_signatures[axis_value][key]

            normalized[axis_value][key] = (
                0.0
                if scale == 0.0
                else (
                    value - means[key]
                ) / scale
            )

    transitions: list[RegimeTransition] = []

    for left_value, right_value in zip(
        axis.values,
        axis.values[1:],
    ):
        squared = [
            (
                normalized[right_value][key]
                - normalized[left_value][key]
            ) ** 2
            for key in signature_keys
        ]

        change_score = math.sqrt(
            statistics.fmean(squared)
        )

        transitions.append(
            RegimeTransition(
                axis_id=axis_id,
                left_value=left_value,
                right_value=right_value,
                change_score=change_score,
                triggered=(
                    change_score >= threshold
                ),
            )
        )

    return tuple(transitions)
