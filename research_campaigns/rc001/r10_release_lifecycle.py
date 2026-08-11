"""RC001 R10 release lifecycle governance."""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from .r10_release_registry import RegistryEntry


class LifecycleError(ValueError):
    """Raised when a release lifecycle transition is invalid."""


_ALLOWED_TRANSITIONS = {
    "registered": {
        "canonical",
        "revoked",
    },
    "canonical": {
        "superseded",
        "revoked",
    },
    "superseded": set(),
    "revoked": set(),
}


def transition_release(
    entry: RegistryEntry,
    *,
    target_state: str,
    reason: str | None = None,
    successor_release_id: str | None = None,
) -> RegistryEntry:
    allowed = _ALLOWED_TRANSITIONS.get(
        entry.state,
        set(),
    )

    if target_state not in allowed:
        raise LifecycleError(
            f"Transition {entry.state!r} -> "
            f"{target_state!r} is not allowed."
        )

    if (
        target_state == "superseded"
        and not successor_release_id
    ):
        raise LifecycleError(
            "Superseded releases require successor_release_id."
        )

    return replace(
        entry,
        state=target_state,
        successor_release_id=successor_release_id,
        reason=reason,
    )


def canonical_release(
    entries: Iterable[RegistryEntry],
) -> RegistryEntry | None:
    canonical = [
        entry
        for entry in entries
        if entry.state == "canonical"
    ]

    if len(canonical) > 1:
        raise LifecycleError(
            "Registry contains more than one canonical release."
        )

    if not canonical:
        return None

    return canonical[0]


def promote_release(
    entries: Iterable[RegistryEntry],
    *,
    release_id: str,
    reason: str | None = None,
) -> list[RegistryEntry]:
    rows = list(entries)

    target = None

    for entry in rows:
        if entry.identity.release_id == release_id:
            target = entry
            break

    if target is None:
        raise LifecycleError(
            f"Unknown release: {release_id}"
        )

    if target.state != "registered":
        raise LifecycleError(
            "Only a registered release may be promoted."
        )

    result: list[RegistryEntry] = []

    for entry in rows:
        if entry.state == "canonical":
            result.append(
                transition_release(
                    entry,
                    target_state="superseded",
                    reason=reason,
                    successor_release_id=release_id,
                )
            )
        elif entry.identity.release_id == release_id:
            result.append(
                transition_release(
                    entry,
                    target_state="canonical",
                    reason=reason,
                )
            )
        else:
            result.append(entry)

    return result


def revoke_release(
    entries: Iterable[RegistryEntry],
    *,
    release_id: str,
    reason: str,
) -> list[RegistryEntry]:
    if not reason.strip():
        raise LifecycleError(
            "Revocation requires a non-empty reason."
        )

    rows = list(entries)
    result: list[RegistryEntry] = []
    found = False

    for entry in rows:
        if entry.identity.release_id == release_id:
            found = True

            result.append(
                transition_release(
                    entry,
                    target_state="revoked",
                    reason=reason,
                )
            )
        else:
            result.append(entry)

    if not found:
        raise LifecycleError(
            f"Unknown release: {release_id}"
        )

    return result
