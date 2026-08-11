from __future__ import annotations

from copy import deepcopy
from typing import Any


IDENTITY_KEYS = {
    "provider",
    "provider_name",
    "model",
    "model_name",
}


def _contains_identity(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).strip().lower() in IDENTITY_KEYS:
                return True
            if _contains_identity(child):
                return True

    elif isinstance(value, list):
        return any(_contains_identity(v) for v in value)

    return False


def project_pre_reveal(publication: dict) -> dict:
    if publication.get("reveal_state") != "sealed":
        raise ValueError(
            "pre-reveal projection requires sealed publication"
        )

    projected = deepcopy(publication)

    if _contains_identity(projected):
        raise ValueError(
            "identity leakage detected in pre-reveal publication"
        )

    return projected


def project_post_reveal(publication: dict) -> dict:
    if publication.get("reveal_state") != "revealed":
        raise ValueError(
            "post-reveal projection requires revealed publication"
        )

    return deepcopy(publication)


def verify_web_projection(
    projection: dict,
    *,
    allow_identity: bool,
) -> dict:
    identity_present = _contains_identity(projection)

    passed = (
        allow_identity
        or not identity_present
    )

    return {
        "passed": passed,
        "identity_present": identity_present,
        "allow_identity": allow_identity,
    }
