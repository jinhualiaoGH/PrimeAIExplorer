"""RC001 R10 release registry validation."""

from __future__ import annotations

from typing import Any, Mapping

from .r10_release_registry import (
    VALID_STATES,
    verify_registry_fingerprint,
)


def validate_registry(
    registry: Mapping[str, Any],
) -> dict[str, Any]:
    errors: list[str] = []

    if (
        registry.get("schema")
        != "primeaiexplorer.rc001.release-registry.v1"
    ):
        errors.append("invalid_schema")

    campaign_id = registry.get(
        "campaign_id"
    )

    if not isinstance(campaign_id, str) or not campaign_id:
        errors.append("invalid_campaign_id")

    entries = registry.get(
        "entries"
    )

    if not isinstance(entries, list):
        errors.append("entries_not_list")
        entries = []

    release_ids: set[str] = set()
    canonical_count = 0

    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(
                f"entry_{index}_not_object"
            )
            continue

        identity = entry.get(
            "identity"
        )

        if not isinstance(identity, dict):
            errors.append(
                f"entry_{index}_invalid_identity"
            )
            continue

        if identity.get("campaign_id") != campaign_id:
            errors.append(
                f"entry_{index}_campaign_mismatch"
            )

        release_id = identity.get(
            "release_id"
        )

        if not isinstance(release_id, str) or not release_id:
            errors.append(
                f"entry_{index}_invalid_release_id"
            )
        elif release_id in release_ids:
            errors.append(
                f"duplicate_release_id:{release_id}"
            )
        else:
            release_ids.add(release_id)

        state = entry.get(
            "state"
        )

        if state not in VALID_STATES:
            errors.append(
                f"entry_{index}_invalid_state"
            )

        if state == "canonical":
            canonical_count += 1

        if (
            state == "superseded"
            and not entry.get("successor_release_id")
        ):
            errors.append(
                f"entry_{index}_missing_successor"
            )

    if canonical_count > 1:
        errors.append(
            "multiple_canonical_releases"
        )

    if not verify_registry_fingerprint(
        registry
    ):
        errors.append(
            "registry_fingerprint_mismatch"
        )

    return {
        "valid": not errors,
        "errors": errors,
        "entry_count": len(entries),
        "canonical_count": canonical_count,
    }


def require_valid_registry(
    registry: Mapping[str, Any],
) -> None:
    result = validate_registry(
        registry
    )

    if not result["valid"]:
        raise ValueError(
            "Invalid release registry: "
            + ", ".join(result["errors"])
        )
