from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from kernel.exceptions import ValidationError

from .contracts import ModelTargetRef
from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


@dataclass(frozen=True, slots=True)
class ModelCohort:
    cohort_id: str
    targets: tuple[ModelTargetRef, ...]
    description: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "cohort_id", _text("cohort_id", self.cohort_id))

        targets = tuple(self.targets)
        if len(targets) < 2:
            raise ValidationError("model cohort requires at least two targets.")
        if any(not isinstance(item, ModelTargetRef) for item in targets):
            raise ValidationError("targets must contain ModelTargetRef values.")

        target_ids = [item.target_id for item in targets]
        if len(target_ids) != len(set(target_ids)):
            raise ValidationError("model cohort target IDs must be unique.")

        object.__setattr__(
            self,
            "targets",
            tuple(sorted(targets, key=lambda item: item.target_id)),
        )

        if self.description is not None:
            object.__setattr__(
                self,
                "description",
                _text("description", self.description),
            )

    @property
    def target_ids(self) -> tuple[str, ...]:
        return tuple(item.target_id for item in self.targets)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j2.0",
            "cohort_id": self.cohort_id,
            "targets": [item.to_dict() for item in self.targets],
            "description": self.description,
        }

    @property
    def cohort_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["cohort_sha256"] = self.cohort_sha256
        return payload


def cohort_from_targets(
    cohort_id: str,
    targets: Iterable[ModelTargetRef],
    *,
    description: str | None = None,
) -> ModelCohort:
    return ModelCohort(
        cohort_id=cohort_id,
        targets=tuple(targets),
        description=description,
    )
