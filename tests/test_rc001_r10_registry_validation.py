from copy import deepcopy

import pytest

from research_campaigns.rc001.r10_registry_validation import (
    require_valid_registry,
    validate_registry,
)
from research_campaigns.rc001.r10_release_registry import (
    RegistryEntry,
    ReleaseIdentity,
    build_registry,
)


def entry(release_id, state):
    return RegistryEntry(
        identity=ReleaseIdentity(
            campaign_id="RC001",
            release_id=release_id,
            release_fingerprint=f"fp-{release_id}",
            source_manifest_sha256=f"sha-{release_id}",
        ),
        state=state,
    )


def registry(entries):
    return build_registry(
        campaign_id="RC001",
        entries=entries,
    )


def test_valid_registry():
    value = registry(
        [entry("r1", "canonical")]
    )

    result = validate_registry(value)

    assert result["valid"] is True
    assert result["canonical_count"] == 1


def test_duplicate_release_ids_rejected():
    value = registry(
        [
            entry("r1", "registered"),
            entry("r1", "registered"),
        ]
    )

    result = validate_registry(value)

    assert result["valid"] is False
    assert "duplicate_release_id:r1" in result["errors"]


def test_multiple_canonical_releases_rejected():
    value = registry(
        [
            entry("r1", "canonical"),
            entry("r2", "canonical"),
        ]
    )

    result = validate_registry(value)

    assert result["valid"] is False
    assert "multiple_canonical_releases" in result["errors"]


def test_tampering_rejected():
    value = registry(
        [entry("r1", "canonical")]
    )

    damaged = deepcopy(value)
    damaged["entries"][0]["state"] = "revoked"

    result = validate_registry(damaged)

    assert result["valid"] is False
    assert "registry_fingerprint_mismatch" in result["errors"]


def test_require_valid_registry_accepts_valid():
    value = registry(
        [entry("r1", "canonical")]
    )

    require_valid_registry(value)


def test_require_valid_registry_rejects_invalid():
    value = registry(
        [entry("r1", "canonical")]
    )

    value["campaign_id"] = "ALTERED"

    with pytest.raises(ValueError):
        require_valid_registry(value)
