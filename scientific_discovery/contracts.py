from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _optional_text(name: str, value: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be a string.")
    return value.strip()


def _sha(name: str, value: str) -> str:
    value = _text(name, value).lower()
    if len(value) != 64 or any(
        char not in "0123456789abcdef"
        for char in value
    ):
        raise ValidationError(
            f"{name} must be a 64-character hexadecimal digest."
        )
    return value


def _unit(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite.")
    if value < 0.0 or value > 1.0:
        raise ValidationError(
            f"{name} must be between 0.0 and 1.0."
        )
    return value


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name} must be numeric.")
    value = float(value)
    if not math.isfinite(value):
        raise ValidationError(f"{name} must be finite.")
    return value


def _string_pairs(
    name: str,
    value: tuple[tuple[str, str], ...],
) -> tuple[tuple[str, str], ...]:
    pairs = tuple(
        (
            _text(f"{name}.key", item[0]),
            _text(f"{name}.value", item[1]),
        )
        for item in value
    )
    keys = [item[0] for item in pairs]
    if len(keys) != len(set(keys)):
        raise ValidationError(
            f"{name} keys must be unique."
        )
    return tuple(sorted(pairs))


class DiscoveryCandidateKind(str, Enum):
    PATTERN = "pattern"
    ANOMALY = "anomaly"
    REGIME = "regime"
    RELATIONSHIP = "relationship"
    INVARIANT = "invariant"
    PREDICTIVE_SIGNAL = "predictive_signal"


class DiscoverySourceRole(str, Enum):
    PRIMARY = "primary"
    SUPPORTING = "supporting"
    CONTEXT = "context"


@dataclass(frozen=True, slots=True)
class ScientificArtifactRef:
    artifact_type: str
    artifact_id: str
    artifact_sha256: str
    role: DiscoverySourceRole = DiscoverySourceRole.PRIMARY

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "artifact_type",
            _text("artifact_type", self.artifact_type),
        )
        object.__setattr__(
            self,
            "artifact_id",
            _text("artifact_id", self.artifact_id),
        )
        object.__setattr__(
            self,
            "artifact_sha256",
            _sha("artifact_sha256", self.artifact_sha256),
        )
        if not isinstance(self.role, DiscoverySourceRole):
            raise ValidationError(
                "role must be DiscoverySourceRole."
            )

    @property
    def key(self) -> tuple[str, str, str]:
        return (
            self.artifact_type,
            self.artifact_id,
            self.artifact_sha256,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_type": self.artifact_type,
            "artifact_id": self.artifact_id,
            "artifact_sha256": self.artifact_sha256,
            "role": self.role.value,
        }


@dataclass(frozen=True, slots=True)
class DiscoverySignal:
    signal_id: str
    metric_id: str
    value: float
    strength: float
    description: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "signal_id",
            _text("signal_id", self.signal_id),
        )
        object.__setattr__(
            self,
            "metric_id",
            _text("metric_id", self.metric_id),
        )
        object.__setattr__(
            self,
            "value",
            _finite("value", self.value),
        )
        object.__setattr__(
            self,
            "strength",
            _unit("strength", self.strength),
        )
        object.__setattr__(
            self,
            "description",
            _optional_text("description", self.description),
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m1.0",
            "signal_id": self.signal_id,
            "metric_id": self.metric_id,
            "value": self.value,
            "strength": self.strength,
            "description": self.description,
        }

    @property
    def signal_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["signal_sha256"] = self.signal_sha256
        return payload


@dataclass(frozen=True, slots=True)
class DiscoveryScope:
    domain: str
    coordinates: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "domain",
            _text("domain", self.domain),
        )
        object.__setattr__(
            self,
            "coordinates",
            _string_pairs("coordinates", self.coordinates),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "domain": self.domain,
            "coordinates": [
                [key, value]
                for key, value in self.coordinates
            ],
        }


@dataclass(frozen=True, slots=True)
class ScientificDiscoveryCandidate:
    candidate_id: str
    kind: DiscoveryCandidateKind
    title: str
    statement: str
    scope: DiscoveryScope
    sources: tuple[ScientificArtifactRef, ...]
    signals: tuple[DiscoverySignal, ...]
    salience: float
    novelty: float
    reproducibility: float
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "candidate_id",
            _text("candidate_id", self.candidate_id),
        )
        if not isinstance(self.kind, DiscoveryCandidateKind):
            raise ValidationError(
                "kind must be DiscoveryCandidateKind."
            )
        object.__setattr__(
            self,
            "title",
            _text("title", self.title),
        )
        object.__setattr__(
            self,
            "statement",
            _text("statement", self.statement),
        )
        if not isinstance(self.scope, DiscoveryScope):
            raise ValidationError(
                "scope must be DiscoveryScope."
            )

        sources = tuple(
            sorted(
                self.sources,
                key=lambda item: (
                    item.artifact_type,
                    item.artifact_id,
                    item.artifact_sha256,
                    item.role.value,
                ),
            )
        )
        if not sources:
            raise ValidationError(
                "discovery candidate requires at least one source."
            )
        if any(
            not isinstance(item, ScientificArtifactRef)
            for item in sources
        ):
            raise ValidationError(
                "sources must contain ScientificArtifactRef values."
            )
        source_keys = [item.key for item in sources]
        if len(source_keys) != len(set(source_keys)):
            raise ValidationError(
                "discovery candidate source artifacts must be unique."
            )
        object.__setattr__(self, "sources", sources)

        signals = tuple(
            sorted(
                self.signals,
                key=lambda item: (
                    item.metric_id,
                    item.signal_id,
                ),
            )
        )
        if not signals:
            raise ValidationError(
                "discovery candidate requires at least one signal."
            )
        if any(
            not isinstance(item, DiscoverySignal)
            for item in signals
        ):
            raise ValidationError(
                "signals must contain DiscoverySignal values."
            )
        signal_ids = [item.signal_id for item in signals]
        if len(signal_ids) != len(set(signal_ids)):
            raise ValidationError(
                "discovery candidate signal IDs must be unique."
            )
        object.__setattr__(self, "signals", signals)

        for name in (
            "salience",
            "novelty",
            "reproducibility",
        ):
            object.__setattr__(
                self,
                name,
                _unit(name, getattr(self, name)),
            )

        tags = tuple(
            sorted(
                {
                    _text("tag", item)
                    for item in self.tags
                }
            )
        )
        object.__setattr__(self, "tags", tags)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m1.0",
            "kind": self.kind.value,
            "title": self.title,
            "statement": self.statement,
            "scope": self.scope.to_dict(),
            "sources": [
                item.to_dict()
                for item in self.sources
            ],
            "signals": [
                item.to_dict()
                for item in self.signals
            ],
            "salience": self.salience,
            "novelty": self.novelty,
            "reproducibility": self.reproducibility,
            "tags": list(self.tags),
        }

    @property
    def candidate_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["candidate_id"] = self.candidate_id
        payload["candidate_sha256"] = self.candidate_sha256
        return payload


@dataclass(frozen=True, slots=True)
class DiscoveryCandidateBatch:
    batch_id: str
    program_id: str
    program_sha256: str
    source_artifacts: tuple[ScientificArtifactRef, ...]
    candidates: tuple[ScientificDiscoveryCandidate, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "batch_id",
            _text("batch_id", self.batch_id),
        )
        object.__setattr__(
            self,
            "program_id",
            _text("program_id", self.program_id),
        )
        object.__setattr__(
            self,
            "program_sha256",
            _sha("program_sha256", self.program_sha256),
        )

        source_artifacts = tuple(
            sorted(
                self.source_artifacts,
                key=lambda item: (
                    item.artifact_type,
                    item.artifact_id,
                    item.artifact_sha256,
                    item.role.value,
                ),
            )
        )
        if not source_artifacts:
            raise ValidationError(
                "candidate batch requires source artifacts."
            )
        if any(
            not isinstance(item, ScientificArtifactRef)
            for item in source_artifacts
        ):
            raise ValidationError(
                "source_artifacts must contain ScientificArtifactRef values."
            )
        source_keys = [item.key for item in source_artifacts]
        if len(source_keys) != len(set(source_keys)):
            raise ValidationError(
                "batch source artifacts must be unique."
            )
        object.__setattr__(
            self,
            "source_artifacts",
            source_artifacts,
        )

        candidates = tuple(
            sorted(
                self.candidates,
                key=lambda item: item.candidate_sha256,
            )
        )
        if not candidates:
            raise ValidationError(
                "candidate batch requires candidates."
            )
        if any(
            not isinstance(item, ScientificDiscoveryCandidate)
            for item in candidates
        ):
            raise ValidationError(
                "candidates must contain ScientificDiscoveryCandidate values."
            )
        candidate_hashes = [
            item.candidate_sha256
            for item in candidates
        ]
        if len(candidate_hashes) != len(set(candidate_hashes)):
            raise ValidationError(
                "candidate batch contains duplicate scientific candidates."
            )

        batch_source_keys = set(source_keys)
        for candidate in candidates:
            if not {
                item.key
                for item in candidate.sources
            }.issubset(batch_source_keys):
                raise ValidationError(
                    "candidate references source outside batch provenance."
                )

        object.__setattr__(self, "candidates", candidates)

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "m1.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "source_artifacts": [
                item.to_dict()
                for item in self.source_artifacts
            ],
            "candidate_sha256s": [
                item.candidate_sha256
                for item in self.candidates
            ],
        }

    @property
    def batch_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["batch_id"] = self.batch_id
        payload["candidates"] = [
            item.to_dict()
            for item in self.candidates
        ]
        payload["batch_sha256"] = self.batch_sha256
        return payload
