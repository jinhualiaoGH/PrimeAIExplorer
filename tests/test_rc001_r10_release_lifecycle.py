import pytest

from research_campaigns.rc001.r10_release_lifecycle import (
    LifecycleError,
    canonical_release,
    promote_release,
    revoke_release,
    transition_release,
)
from research_campaigns.rc001.r10_release_registry import (
    RegistryEntry,
    ReleaseIdentity,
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


def test_registered_can_become_canonical():
    result = transition_release(
        entry("r1", "registered"),
        target_state="canonical",
    )

    assert result.state == "canonical"


def test_canonical_can_be_superseded():
    result = transition_release(
        entry("r1", "canonical"),
        target_state="superseded",
        successor_release_id="r2",
    )

    assert result.state == "superseded"
    assert result.successor_release_id == "r2"


def test_superseded_requires_successor():
    with pytest.raises(LifecycleError):
        transition_release(
            entry("r1", "canonical"),
            target_state="superseded",
        )


def test_superseded_is_terminal():
    with pytest.raises(LifecycleError):
        transition_release(
            entry("r1", "superseded"),
            target_state="canonical",
        )


def test_revoked_is_terminal():
    with pytest.raises(LifecycleError):
        transition_release(
            entry("r1", "revoked"),
            target_state="canonical",
        )


def test_promote_first_release():
    rows = [
        entry("r1", "registered"),
    ]

    result = promote_release(
        rows,
        release_id="r1",
    )

    assert canonical_release(
        result
    ).identity.release_id == "r1"


def test_promote_supersedes_previous_canonical():
    rows = [
        entry("r1", "canonical"),
        entry("r2", "registered"),
    ]

    result = promote_release(
        rows,
        release_id="r2",
        reason="new validated release",
    )

    by_id = {
        row.identity.release_id: row
        for row in result
    }

    assert by_id["r1"].state == "superseded"
    assert by_id["r1"].successor_release_id == "r2"
    assert by_id["r2"].state == "canonical"


def test_multiple_canonical_entries_rejected():
    with pytest.raises(LifecycleError):
        canonical_release(
            [
                entry("r1", "canonical"),
                entry("r2", "canonical"),
            ]
        )


def test_revoke_requires_reason():
    with pytest.raises(LifecycleError):
        revoke_release(
            [entry("r1", "registered")],
            release_id="r1",
            reason="",
        )


def test_revoke_registered_release():
    result = revoke_release(
        [entry("r1", "registered")],
        release_id="r1",
        reason="invalid evidence",
    )

    assert result[0].state == "revoked"
    assert result[0].reason == "invalid evidence"
