from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json


@dataclass(frozen=True, slots=True)
class PhaseJArchitectureContract:
    architecture_id: str = "PrimeAIExplorer-Phase-J"
    architecture_version: str = "5.0.0"
    phase_sequence: tuple[str, ...] = (
        "J1",
        "J2",
        "J3",
        "J4",
        "J5",
        "J6",
        "J7",
        "J8",
    )
    scientific_layers: tuple[str, ...] = (
        "comparative_study_contracts",
        "experimental_matrix",
        "comparative_statistics",
        "statistical_inference",
        "ranking_and_pareto",
        "behavioral_discovery",
        "hypothesis_and_evidence",
        "comparative_science_observatory",
    )

    def __post_init__(self) -> None:
        if not isinstance(self.architecture_id, str) or not self.architecture_id.strip():
            raise ValidationError("architecture_id must be non-empty.")
        if not isinstance(self.architecture_version, str) or not self.architecture_version.strip():
            raise ValidationError("architecture_version must be non-empty.")

        phases = tuple(self.phase_sequence)
        layers = tuple(self.scientific_layers)

        if phases != (
            "J1", "J2", "J3", "J4",
            "J5", "J6", "J7", "J8",
        ):
            raise ValidationError(
                "Phase J architecture requires the canonical J1-J8 sequence."
            )

        if len(layers) != len(phases):
            raise ValidationError(
                "scientific layer count must match phase count."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j8.0",
            "architecture_id": self.architecture_id,
            "architecture_version": self.architecture_version,
            "phase_sequence": list(self.phase_sequence),
            "scientific_layers": list(self.scientific_layers),
        }

    @property
    def architecture_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["architecture_sha256"] = self.architecture_sha256
        return payload
