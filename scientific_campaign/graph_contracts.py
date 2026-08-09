from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from kernel.exceptions import ValidationError

from .identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
    return value.strip()


def _positive_int(name: str, value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{name} must be a positive integer.")
    return value


class RunNodeKind(str, Enum):
    EXECUTION = "execution"
    ANALYSIS = "analysis"
    PUBLICATION = "publication"


class DependencyKind(str, Enum):
    HARD = "hard"
    SOFT = "soft"


@dataclass(frozen=True, slots=True)
class RuntimeBinding:
    runtime_id: str
    bridge_phase: str
    handler: str
    provider_id: str | None = None
    model_id: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "runtime_id", _text("runtime_id", self.runtime_id))
        object.__setattr__(self, "bridge_phase", _text("bridge_phase", self.bridge_phase))
        object.__setattr__(self, "handler", _text("handler", self.handler))

        if self.bridge_phase != "H":
            raise ValidationError(
                "K2 execution runtime bindings must bridge to Phase H."
            )

        if self.provider_id is not None:
            object.__setattr__(
                self,
                "provider_id",
                _text("provider_id", self.provider_id),
            )
        if self.model_id is not None:
            object.__setattr__(
                self,
                "model_id",
                _text("model_id", self.model_id),
            )

    @property
    def binding_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "runtime_id": self.runtime_id,
            "bridge_phase": self.bridge_phase,
            "handler": self.handler,
            "provider_id": self.provider_id,
            "model_id": self.model_id,
        }


@dataclass(frozen=True, slots=True)
class CampaignRunNode:
    node_id: str
    run_id: str
    campaign_sha256: str
    input_id: str
    target_id: str
    ordinal: int
    kind: RunNodeKind
    runtime_binding: RuntimeBinding

    def __post_init__(self) -> None:
        for name in (
            "node_id",
            "run_id",
            "campaign_sha256",
            "input_id",
            "target_id",
        ):
            object.__setattr__(
                self,
                name,
                _text(name, getattr(self, name)),
            )

        object.__setattr__(
            self,
            "ordinal",
            _positive_int("ordinal", self.ordinal),
        )

        if not isinstance(self.kind, RunNodeKind):
            try:
                object.__setattr__(
                    self,
                    "kind",
                    RunNodeKind(self.kind),
                )
            except Exception as exc:
                raise ValidationError("invalid run node kind.") from exc

        if not isinstance(self.runtime_binding, RuntimeBinding):
            raise ValidationError(
                "runtime_binding must be RuntimeBinding."
            )

    @property
    def node_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "run_id": self.run_id,
            "campaign_sha256": self.campaign_sha256,
            "input_id": self.input_id,
            "target_id": self.target_id,
            "ordinal": self.ordinal,
            "kind": self.kind.value,
            "runtime_binding": self.runtime_binding.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class CampaignDependency:
    upstream_node_id: str
    downstream_node_id: str
    kind: DependencyKind = DependencyKind.HARD
    reason: str = "execution-order"

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "upstream_node_id",
            _text("upstream_node_id", self.upstream_node_id),
        )
        object.__setattr__(
            self,
            "downstream_node_id",
            _text("downstream_node_id", self.downstream_node_id),
        )
        object.__setattr__(self, "reason", _text("reason", self.reason))

        if self.upstream_node_id == self.downstream_node_id:
            raise ValidationError("dependency cannot point to the same node.")

        if not isinstance(self.kind, DependencyKind):
            try:
                object.__setattr__(
                    self,
                    "kind",
                    DependencyKind(self.kind),
                )
            except Exception as exc:
                raise ValidationError("invalid dependency kind.") from exc

    @property
    def dependency_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "upstream_node_id": self.upstream_node_id,
            "downstream_node_id": self.downstream_node_id,
            "kind": self.kind.value,
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class ExecutionWave:
    wave_index: int
    node_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "wave_index",
            _positive_int("wave_index", self.wave_index),
        )

        node_ids = tuple(
            sorted(
                {
                    _text("node_id", node_id)
                    for node_id in self.node_ids
                }
            )
        )

        if not node_ids:
            raise ValidationError("execution wave requires nodes.")

        object.__setattr__(self, "node_ids", node_ids)

    @property
    def wave_sha256(self) -> str:
        return sha256_json(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        return {
            "wave_index": self.wave_index,
            "node_ids": list(self.node_ids),
        }
