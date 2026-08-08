from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from kernel.exceptions import ValidationError

from .contracts import ComparativeStudyDefinition


@dataclass(slots=True)
class ComparativeStudyRegistry:
    _studies: dict[str, ComparativeStudyDefinition] = field(default_factory=dict)

    def register(self, study: ComparativeStudyDefinition) -> bool:
        if not isinstance(study, ComparativeStudyDefinition):
            raise ValidationError(
                "study must be ComparativeStudyDefinition."
            )

        existing = self._studies.get(study.study_id)
        if existing is None:
            self._studies[study.study_id] = study
            return True

        if existing.study_sha256 == study.study_sha256:
            return False

        raise ValidationError(
            f"study ID conflict: {study.study_id}"
        )

    def get(self, study_id: str) -> ComparativeStudyDefinition:
        try:
            return self._studies[study_id]
        except KeyError:
            raise KeyError(study_id) from None

    def contains(self, study_id: str) -> bool:
        return study_id in self._studies

    def list(self) -> tuple[ComparativeStudyDefinition, ...]:
        return tuple(
            self._studies[key]
            for key in sorted(self._studies)
        )

    def register_many(
        self,
        studies: Iterable[ComparativeStudyDefinition],
    ) -> tuple[bool, ...]:
        return tuple(self.register(study) for study in studies)
