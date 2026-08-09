from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


class ScientificDiscoveryStage(str, Enum):
    M1_CANDIDATES = "m1_candidates"
    M2_EXTRACTION = "m2_extraction"
    M3_EVALUATION = "m3_evaluation"
    M4_HYPOTHESES = "m4_hypotheses"
    M5_EXPERIMENT_DESIGN = "m5_experiment_design"
    M6_EVIDENCE_EVOLUTION = "m6_evidence_evolution"
    M7_PROVENANCE = "m7_provenance"


@dataclass(frozen=True, slots=True)
class ScientificDiscoveryStageRef:
    stage: ScientificDiscoveryStage
    artifact_sha256: str
    artifact_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.stage, ScientificDiscoveryStage):
            raise ValidationError("stage must be ScientificDiscoveryStage.")
        object.__setattr__(
            self,
            "artifact_sha256",
            _sha("artifact_sha256", self.artifact_sha256),
        )
        object.__setattr__(
            self,
            "artifact_id",
            _text("artifact_id", self.artifact_id),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m8.0",
            "stage": self.stage.value,
            "artifact_sha256": self.artifact_sha256,
        }

    @property
    def stage_ref_sha256(self) -> str:
        return sha256_json(self.identity_payload())


@dataclass(frozen=True, slots=True)
class ScientificDiscoveryArchitectureSnapshot:
    snapshot_id: str
    program_id: str
    program_sha256: str
    stage_refs: tuple[ScientificDiscoveryStageRef, ...]
    provenance_graph_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "snapshot_id", _text("snapshot_id", self.snapshot_id)
        )
        object.__setattr__(
            self, "program_id", _text("program_id", self.program_id)
        )
        object.__setattr__(
            self, "program_sha256", _sha("program_sha256", self.program_sha256)
        )
        object.__setattr__(
            self,
            "provenance_graph_sha256",
            _sha("provenance_graph_sha256", self.provenance_graph_sha256),
        )

        refs = tuple(sorted(self.stage_refs, key=lambda x: x.stage.value))
        if len(refs) != len(ScientificDiscoveryStage):
            raise ValidationError(
                "architecture snapshot requires exactly one reference for every M1-M7 stage."
            )
        if any(not isinstance(x, ScientificDiscoveryStageRef) for x in refs):
            raise ValidationError(
                "stage_refs must contain ScientificDiscoveryStageRef values."
            )

        stages = [x.stage for x in refs]
        if len(stages) != len(set(stages)):
            raise ValidationError("architecture snapshot contains duplicate stages.")
        if set(stages) != set(ScientificDiscoveryStage):
            raise ValidationError("architecture snapshot stage coverage is incomplete.")

        m7 = next(x for x in refs if x.stage is ScientificDiscoveryStage.M7_PROVENANCE)
        if m7.artifact_sha256 != self.provenance_graph_sha256:
            raise ValidationError(
                "M7 stage reference must equal provenance_graph_sha256."
            )

        object.__setattr__(self, "stage_refs", refs)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m8.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "stage_ref_sha256s": [
                x.stage_ref_sha256 for x in self.stage_refs
            ],
            "provenance_graph_sha256": self.provenance_graph_sha256,
        }

    @property
    def snapshot_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["snapshot_id"] = self.snapshot_id
        p["stage_refs"] = [
            {
                **x.identity_payload(),
                "artifact_id": x.artifact_id,
                "stage_ref_sha256": x.stage_ref_sha256,
            }
            for x in self.stage_refs
        ]
        p["snapshot_sha256"] = self.snapshot_sha256
        return p


@dataclass(frozen=True, slots=True)
class AutonomousDiscoveryCycleResult:
    cycle_id: str
    snapshot_sha256: str
    complete: bool
    terminal_artifact_sha256: str
    lineage_query_sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "cycle_id", _text("cycle_id", self.cycle_id)
        )
        object.__setattr__(
            self, "snapshot_sha256", _sha("snapshot_sha256", self.snapshot_sha256)
        )
        object.__setattr__(
            self,
            "terminal_artifact_sha256",
            _sha("terminal_artifact_sha256", self.terminal_artifact_sha256),
        )
        object.__setattr__(
            self,
            "lineage_query_sha256",
            _sha("lineage_query_sha256", self.lineage_query_sha256),
        )
        object.__setattr__(self, "complete", bool(self.complete))

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m8.0",
            "snapshot_sha256": self.snapshot_sha256,
            "complete": self.complete,
            "terminal_artifact_sha256": self.terminal_artifact_sha256,
            "lineage_query_sha256": self.lineage_query_sha256,
        }

    @property
    def cycle_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        p = self.identity_payload()
        p["cycle_id"] = self.cycle_id
        p["cycle_sha256"] = self.cycle_sha256
        return p
