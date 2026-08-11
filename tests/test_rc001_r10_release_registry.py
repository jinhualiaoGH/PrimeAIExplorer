from research_campaigns.rc001.r10_release_registry import (
    RegistryEntry,
    ReleaseIdentity,
    build_registry,
    load_registry,
    verify_registry_fingerprint,
    write_registry,
)


def identity(release_id="release-001"):
    return ReleaseIdentity(
        campaign_id="RC001",
        release_id=release_id,
        release_fingerprint=f"fingerprint-{release_id}",
        source_manifest_sha256=f"manifest-{release_id}",
    )


def test_build_registry_is_deterministic():
    entry = RegistryEntry(
        identity=identity(),
        state="canonical",
    )

    first = build_registry(
        campaign_id="RC001",
        entries=[entry],
    )

    second = build_registry(
        campaign_id="RC001",
        entries=[entry],
    )

    assert first == second
    assert verify_registry_fingerprint(first)


def test_registry_fingerprint_detects_tampering():
    registry = build_registry(
        campaign_id="RC001",
        entries=[
            RegistryEntry(
                identity=identity(),
                state="canonical",
            )
        ],
    )

    registry["entries"][0]["state"] = "revoked"

    assert not verify_registry_fingerprint(
        registry
    )


def test_registry_round_trip(tmp_path):
    registry = build_registry(
        campaign_id="RC001",
        entries=[
            RegistryEntry(
                identity=identity(),
                state="registered",
            )
        ],
    )

    path = tmp_path / "registry.json"

    write_registry(
        path,
        registry,
    )

    assert load_registry(path) == registry


def test_campaign_mismatch_rejected():
    entry = RegistryEntry(
        identity=ReleaseIdentity(
            campaign_id="OTHER",
            release_id="release-001",
            release_fingerprint="abc",
            source_manifest_sha256="def",
        ),
        state="registered",
    )

    try:
        build_registry(
            campaign_id="RC001",
            entries=[entry],
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Campaign mismatch was not rejected."
        )


def test_invalid_state_rejected():
    try:
        RegistryEntry(
            identity=identity(),
            state="unknown",
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Invalid lifecycle state was accepted."
        )
