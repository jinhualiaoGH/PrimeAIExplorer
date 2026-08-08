from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from kernel.exceptions import ValidationError

from .contracts import MetricDirection
from .identity import sha256_json


@dataclass(frozen=True, slots=True)
class DominanceRelation:
    dominator_target_id: str
    dominated_target_id: str
    strict_metrics: tuple[str, ...]
    equal_metrics: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.dominator_target_id == self.dominated_target_id:
            raise ValidationError(
                "dominance relation requires distinct targets."
            )
        object.__setattr__(
            self,
            "strict_metrics",
            tuple(sorted(set(self.strict_metrics))),
        )
        object.__setattr__(
            self,
            "equal_metrics",
            tuple(sorted(set(self.equal_metrics))),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "dominator_target_id": self.dominator_target_id,
            "dominated_target_id": self.dominated_target_id,
            "strict_metrics": list(self.strict_metrics),
            "equal_metrics": list(self.equal_metrics),
        }


@dataclass(frozen=True, slots=True)
class ParetoFront:
    target_ids: tuple[str, ...]
    dominance_relations: tuple[DominanceRelation, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "target_ids",
            tuple(sorted(set(self.target_ids))),
        )
        object.__setattr__(
            self,
            "dominance_relations",
            tuple(
                sorted(
                    self.dominance_relations,
                    key=lambda item: (
                        item.dominator_target_id,
                        item.dominated_target_id,
                    ),
                )
            ),
        )

    @property
    def pareto_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j5.0",
            "target_ids": list(self.target_ids),
            "dominance_relations": [
                item.to_dict()
                for item in self.dominance_relations
            ],
        }


def dominance_relation(
    *,
    left_target_id: str,
    right_target_id: str,
    left_values: Mapping[str, float],
    right_values: Mapping[str, float],
    directions: Mapping[str, MetricDirection],
    tolerance: float = 0.0,
) -> DominanceRelation | None:
    if tolerance < 0:
        raise ValidationError("tolerance cannot be negative.")

    strict: list[str] = []
    equal: list[str] = []

    for metric_id in sorted(directions):
        direction = directions[metric_id]
        if direction == MetricDirection.DESCRIPTIVE:
            continue
        if metric_id not in left_values or metric_id not in right_values:
            continue

        left = float(left_values[metric_id])
        right = float(right_values[metric_id])
        delta = left - right

        if abs(delta) <= tolerance:
            equal.append(metric_id)
            continue

        if direction == MetricDirection.HIGHER_IS_BETTER:
            if delta > 0:
                strict.append(metric_id)
            else:
                return None
        elif direction == MetricDirection.LOWER_IS_BETTER:
            if delta < 0:
                strict.append(metric_id)
            else:
                return None

    if not strict:
        return None

    return DominanceRelation(
        dominator_target_id=left_target_id,
        dominated_target_id=right_target_id,
        strict_metrics=tuple(strict),
        equal_metrics=tuple(equal),
    )


def build_pareto_front(
    *,
    target_values: Mapping[str, Mapping[str, float]],
    directions: Mapping[str, MetricDirection],
    tolerance: float = 0.0,
) -> ParetoFront:
    target_ids = tuple(sorted(target_values))
    relations: list[DominanceRelation] = []
    dominated: set[str] = set()

    for left in target_ids:
        for right in target_ids:
            if left == right:
                continue

            relation = dominance_relation(
                left_target_id=left,
                right_target_id=right,
                left_values=target_values[left],
                right_values=target_values[right],
                directions=directions,
                tolerance=tolerance,
            )
            if relation is not None:
                relations.append(relation)
                dominated.add(right)

    front = tuple(
        target_id
        for target_id in target_ids
        if target_id not in dominated
    )

    return ParetoFront(
        target_ids=front,
        dominance_relations=tuple(relations),
    )
