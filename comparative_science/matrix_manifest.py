from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json
from .matrix import ExperimentalMatrix


@dataclass(frozen=True, slots=True)
class ExperimentalMatrixManifest:
    matrix_id: str
    matrix_sha256: str
    study_id: str
    study_sha256: str
    cell_count: int
    comparison_pair_count: int
    axis_ids: tuple[str, ...]
    target_ids: tuple[str, ...]
    repetitions: int

    @classmethod
    def from_matrix(
        cls,
        matrix: ExperimentalMatrix,
    ) -> "ExperimentalMatrixManifest":
        if not isinstance(matrix, ExperimentalMatrix):
            raise ValidationError(
                "matrix must be ExperimentalMatrix."
            )
        return cls(
            matrix_id=matrix.matrix_id,
            matrix_sha256=matrix.matrix_sha256,
            study_id=matrix.study_id,
            study_sha256=matrix.study_sha256,
            cell_count=matrix.cell_count,
            comparison_pair_count=matrix.comparison_pair_count,
            axis_ids=matrix.axis_ids,
            target_ids=matrix.target_ids,
            repetitions=matrix.repetitions,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "j2.0",
            "matrix_id": self.matrix_id,
            "matrix_sha256": self.matrix_sha256,
            "study_id": self.study_id,
            "study_sha256": self.study_sha256,
            "cell_count": self.cell_count,
            "comparison_pair_count": self.comparison_pair_count,
            "axis_ids": list(self.axis_ids),
            "target_ids": list(self.target_ids),
            "repetitions": self.repetitions,
        }

    @property
    def manifest_sha256(self) -> str:
        return sha256_json(self.to_dict())
