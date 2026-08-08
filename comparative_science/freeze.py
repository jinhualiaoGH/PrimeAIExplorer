from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .architecture import PhaseJArchitectureContract
from .identity import sha256_json
from .observatory import ComparativeScienceObservatorySnapshot


@dataclass(frozen=True, slots=True)
class PhaseJFreezeManifest:
    release_name: str
    architecture_version: str
    architecture_sha256: str
    workflow_sha256: str
    observatory_snapshot_sha256: str
    phase_tags: tuple[str, ...]

    def __post_init__(self) -> None:
        expected_tags = tuple(
            f"v5.0.0-phase-j{i}"
            for i in range(1, 9)
        )
        if tuple(self.phase_tags) != expected_tags:
            raise ValidationError(
                "Phase J freeze manifest requires canonical J1-J8 tags."
            )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "j8.0",
            "release_name": self.release_name,
            "architecture_version": self.architecture_version,
            "architecture_sha256": self.architecture_sha256,
            "workflow_sha256": self.workflow_sha256,
            "observatory_snapshot_sha256":
                self.observatory_snapshot_sha256,
            "phase_tags": list(self.phase_tags),
        }

    @property
    def freeze_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["freeze_sha256"] = self.freeze_sha256
        return payload


def build_phase_j_freeze_manifest(
    *,
    architecture: PhaseJArchitectureContract,
    snapshot: ComparativeScienceObservatorySnapshot,
) -> PhaseJFreezeManifest:
    return PhaseJFreezeManifest(
        release_name="PrimeAIExplorer Phase J",
        architecture_version=architecture.architecture_version,
        architecture_sha256=architecture.architecture_sha256,
        workflow_sha256=snapshot.workflow.workflow_sha256,
        observatory_snapshot_sha256=snapshot.snapshot_sha256,
        phase_tags=tuple(
            f"v5.0.0-phase-j{i}"
            for i in range(1, 9)
        ),
    )
