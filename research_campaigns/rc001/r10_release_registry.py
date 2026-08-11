"""RC001 R10 canonical scientific campaign release registry.

The registry records immutable R9 release identities while maintaining
mutable governance state separately from the underlying release artifact.

A release artifact is never rewritten by R10.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping


VALID_STATES = frozenset(
    {
        "registered",
        "canonical",
        "superseded",
        "revoked",
    }
)


def canonical_json(value: Any) -> str:
    """Return deterministic JSON suitable for hashing."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def stable_sha256(value: Any) -> str:
    """Return SHA-256 of canonical JSON."""
    return hashlib.sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True)
class ReleaseIdentity:
    campaign_id: str
    release_id: str
    release_fingerprint: str
    source_manifest_sha256: str


@dataclass(frozen=True)
class RegistryEntry:
    identity: ReleaseIdentity
    state: str
    predecessor_release_id: str | None = None
    successor_release_id: str | None = None
    reason: str | None = None

    def __post_init__(self) -> None:
        if self.state not in VALID_STATES:
            raise ValueError(
                f"Invalid release lifecycle state: {self.state}"
            )


def entry_to_dict(entry: RegistryEntry) -> dict[str, Any]:
    return asdict(entry)


def build_registry(
    *,
    campaign_id: str,
    entries: Iterable[RegistryEntry],
) -> dict[str, Any]:
    rows = list(entries)

    for entry in rows:
        if entry.identity.campaign_id != campaign_id:
            raise ValueError(
                "Registry entry campaign does not match registry campaign."
            )

    payload: dict[str, Any] = {
        "schema": "primeaiexplorer.rc001.release-registry.v1",
        "campaign_id": campaign_id,
        "entries": [
            entry_to_dict(entry)
            for entry in rows
        ],
    }

    payload["registry_fingerprint"] = stable_sha256(payload)

    return payload


def write_registry(
    path: str | Path,
    registry: Mapping[str, Any],
) -> None:
    target = Path(path)
    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    target.write_text(
        json.dumps(
            dict(registry),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )


def load_registry(
    path: str | Path,
) -> dict[str, Any]:
    return json.loads(
        Path(path).read_text(
            encoding="utf-8"
        )
    )


def registry_payload_without_fingerprint(
    registry: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        key: value
        for key, value in registry.items()
        if key != "registry_fingerprint"
    }


def verify_registry_fingerprint(
    registry: Mapping[str, Any],
) -> bool:
    observed = registry.get(
        "registry_fingerprint"
    )

    expected = stable_sha256(
        registry_payload_without_fingerprint(
            registry
        )
    )

    return observed == expected
