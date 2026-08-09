from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from kernel.exceptions import ValidationError
from scientific_campaign.identity import sha256_json


def _text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string.")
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


@dataclass(frozen=True, slots=True)
class ResearchProgramArchitectureSnapshot:
    program_id: str
    program_sha256: str
    portfolio_sha256: str
    cycle_sha256s: tuple[str, ...]
    cycle_result_sha256s: tuple[str, ...]
    final_active_node_ids: tuple[str, ...]
    final_retired_node_ids: tuple[str, ...]

    def __post_init__(self) -> None:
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
        object.__setattr__(
            self,
            "portfolio_sha256",
            _sha("portfolio_sha256", self.portfolio_sha256),
        )

        cycle_sha256s = tuple(
            _sha("cycle_sha256", item)
            for item in self.cycle_sha256s
        )
        cycle_result_sha256s = tuple(
            _sha("cycle_result_sha256", item)
            for item in self.cycle_result_sha256s
        )

        if len(cycle_sha256s) != len(cycle_result_sha256s):
            raise ValidationError(
                "cycle SHA collections must have equal length."
            )

        object.__setattr__(
            self,
            "cycle_sha256s",
            cycle_sha256s,
        )
        object.__setattr__(
            self,
            "cycle_result_sha256s",
            cycle_result_sha256s,
        )

        active = tuple(
            sorted(
                {
                    _text("final_active_node_id", item)
                    for item in self.final_active_node_ids
                }
            )
        )
        retired = tuple(
            sorted(
                {
                    _text("final_retired_node_id", item)
                    for item in self.final_retired_node_ids
                }
            )
        )

        if set(active) & set(retired):
            raise ValidationError(
                "final active and retired node sets must be disjoint."
            )

        object.__setattr__(
            self,
            "final_active_node_ids",
            active,
        )
        object.__setattr__(
            self,
            "final_retired_node_ids",
            retired,
        )

    def identity_payload(self) -> dict[str, Any]:
        return {
            "schema_version": "l8.0",
            "program_id": self.program_id,
            "program_sha256": self.program_sha256,
            "portfolio_sha256": self.portfolio_sha256,
            "cycle_sha256s": list(self.cycle_sha256s),
            "cycle_result_sha256s": list(self.cycle_result_sha256s),
            "final_active_node_ids": list(self.final_active_node_ids),
            "final_retired_node_ids": list(self.final_retired_node_ids),
        }

    @property
    def snapshot_sha256(self) -> str:
        return sha256_json(self.identity_payload())

    def to_dict(self) -> dict[str, Any]:
        payload = self.identity_payload()
        payload["snapshot_sha256"] = self.snapshot_sha256
        return payload
