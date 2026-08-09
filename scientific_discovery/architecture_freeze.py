from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json

from .integration_contracts import (
    AutonomousDiscoveryCycleResult,
    ScientificDiscoveryArchitectureSnapshot,
)


@dataclass(frozen=True, slots=True)
class ScientificDiscoveryFreezeManifest:
    release_id: str
    architecture_version: str
    snapshot_sha256: str
    cycle_sha256: str
    invariant_names: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.release_id, str) or not self.release_id.strip():
            raise ValidationError("release_id must be non-empty.")
        if self.architecture_version != "8.0.0":
            raise ValidationError(
                "M8 freeze manifest architecture_version must be 8.0.0."
            )
        if not self.invariant_names:
            raise ValidationError("freeze manifest requires invariants.")
        object.__setattr__(
            self,
            "invariant_names",
            tuple(sorted(set(self.invariant_names))),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m8.0",
            "architecture_version": self.architecture_version,
            "snapshot_sha256": self.snapshot_sha256,
            "cycle_sha256": self.cycle_sha256,
            "invariant_names": list(self.invariant_names),
        }

    @property
    def manifest_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["release_id"] = self.release_id
        p["manifest_sha256"] = self.manifest_sha256
        return p


class ScientificDiscoveryArchitectureFreezer:
    REQUIRED_INVARIANTS = (
        "deterministic_identity",
        "immutable_stage_artifacts",
        "provenance_complete",
        "scientific_truth_boundary",
        "closed_loop_evidence_update",
        "backward_compatibility",
    )

    def freeze(
        self,
        *,
        snapshot: ScientificDiscoveryArchitectureSnapshot,
        cycle_result: AutonomousDiscoveryCycleResult,
        release_id: str = "PrimeAIExplorer-v8.0",
    ) -> ScientificDiscoveryFreezeManifest:
        if not isinstance(snapshot, ScientificDiscoveryArchitectureSnapshot):
            raise ValidationError(
                "snapshot must be ScientificDiscoveryArchitectureSnapshot."
            )
        if not isinstance(cycle_result, AutonomousDiscoveryCycleResult):
            raise ValidationError(
                "cycle_result must be AutonomousDiscoveryCycleResult."
            )
        if not cycle_result.complete:
            raise ValidationError(
                "cannot freeze incomplete autonomous discovery cycle."
            )
        if cycle_result.snapshot_sha256 != snapshot.snapshot_sha256:
            raise ValidationError(
                "cycle result does not belong to supplied architecture snapshot."
            )

        return ScientificDiscoveryFreezeManifest(
            release_id=release_id,
            architecture_version="8.0.0",
            snapshot_sha256=snapshot.snapshot_sha256,
            cycle_sha256=cycle_result.cycle_sha256,
            invariant_names=self.REQUIRED_INVARIANTS,
        )
