from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(
        ch not in "0123456789abcdef"
        for ch in value
    ):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


@dataclass(frozen=True, slots=True)
class PhaseKArchitectureManifest:
    architecture_id: str
    architecture_version: str
    phase_tags: tuple[str, ...]
    public_symbols: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "architecture_id",
            _text("architecture_id", self.architecture_id),
        )
        object.__setattr__(
            self,
            "architecture_version",
            _text(
                "architecture_version",
                self.architecture_version,
            ),
        )

        phase_tags = tuple(
            sorted(
                {
                    _text("phase_tag", item)
                    for item in self.phase_tags
                }
            )
        )
        public_symbols = tuple(
            sorted(
                {
                    _text("public_symbol", item)
                    for item in self.public_symbols
                }
            )
        )

        if not phase_tags:
            raise ValidationError(
                "Phase K architecture manifest requires phase tags."
            )
        if not public_symbols:
            raise ValidationError(
                "Phase K architecture manifest requires public symbols."
            )

        object.__setattr__(
            self,
            "phase_tags",
            phase_tags,
        )
        object.__setattr__(
            self,
            "public_symbols",
            public_symbols,
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k8.0",
            "architecture_id": self.architecture_id,
            "architecture_version": self.architecture_version,
            "phase_tags": list(self.phase_tags),
            "public_symbols": list(self.public_symbols),
        }

    @property
    def manifest_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["manifest_sha256"] = self.manifest_sha256
        return payload


@dataclass(frozen=True, slots=True)
class PhaseKIntegrationResult:
    campaign_sha256: str
    graph_sha256: str
    state_sha256: str
    observation_batch_sha256: str
    analysis_pipeline_sha256: str
    scientific_result_sha256: str
    publication_bundle_sha256: str
    architecture_manifest_sha256: str
    publication_artifact_shas: tuple[tuple[str, str], ...]

    def __post_init__(self) -> None:
        for name in (
            "campaign_sha256",
            "graph_sha256",
            "state_sha256",
            "observation_batch_sha256",
            "analysis_pipeline_sha256",
            "scientific_result_sha256",
            "publication_bundle_sha256",
            "architecture_manifest_sha256",
        ):
            object.__setattr__(
                self,
                name,
                _sha(name, getattr(self, name)),
            )

        artifact_shas = tuple(
            sorted(
                (
                    _text("artifact_name", name),
                    _sha("artifact_sha256", digest),
                )
                for name, digest in self.publication_artifact_shas
            )
        )

        names = [
            item[0]
            for item in artifact_shas
        ]

        if len(names) != len(set(names)):
            raise ValidationError(
                "publication artifact names must be unique."
            )

        if not artifact_shas:
            raise ValidationError(
                "Phase K integration result requires publication artifacts."
            )

        object.__setattr__(
            self,
            "publication_artifact_shas",
            artifact_shas,
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "k8.0",
            "campaign_sha256": self.campaign_sha256,
            "graph_sha256": self.graph_sha256,
            "state_sha256": self.state_sha256,
            "observation_batch_sha256": (
                self.observation_batch_sha256
            ),
            "analysis_pipeline_sha256": (
                self.analysis_pipeline_sha256
            ),
            "scientific_result_sha256": (
                self.scientific_result_sha256
            ),
            "publication_bundle_sha256": (
                self.publication_bundle_sha256
            ),
            "architecture_manifest_sha256": (
                self.architecture_manifest_sha256
            ),
            "publication_artifact_shas": [
                [name, digest]
                for name, digest in self.publication_artifact_shas
            ],
        }

    @property
    def integration_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["integration_sha256"] = self.integration_sha256
        return payload
