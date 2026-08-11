import json

import pytest

from research_campaigns.rc001.r9_release_manifest import (
    ArtifactRecord,
    build_release_manifest,
    write_release_manifest,
)


FINGERPRINT = "a" * 64


def record(path):
    return ArtifactRecord(
        path=path,
        role="evidence",
        sha256="b" * 64,
        bytes=10,
    )


def build(artifacts):
    return build_release_manifest(
        campaign_id="RC001",
        scientific_fingerprint_sha256=FINGERPRINT,
        source_commit="commit-123",
        source_tag="tag-123",
        artifacts=artifacts,
    )


def test_manifest_is_deterministic():
    a = build(
        [
            record("b.json"),
            record("a.json"),
        ]
    )

    b = build(
        [
            record("a.json"),
            record("b.json"),
        ]
    )

    assert a == b


def test_manifest_has_release_fingerprint():
    manifest = build(
        [record("a.json")]
    )

    assert len(
        manifest[
            "release_fingerprint_sha256"
        ]
    ) == 64


def test_duplicate_path_rejected():
    with pytest.raises(
        ValueError,
        match="Duplicate",
    ):
        build(
            [
                record("a.json"),
                record("a.json"),
            ]
        )


def test_path_traversal_rejected():
    with pytest.raises(ValueError):
        build(
            [
                record("../secret.json")
            ]
        )


def test_invalid_scientific_fingerprint():
    with pytest.raises(ValueError):
        build_release_manifest(
            campaign_id="RC001",
            scientific_fingerprint_sha256="bad",
            source_commit="c",
            source_tag="t",
            artifacts=[],
        )


def test_manifest_write_is_idempotent(tmp_path):
    manifest = build([])

    path = tmp_path / "manifest.json"

    write_release_manifest(
        path,
        manifest,
    )

    before = path.read_bytes()

    write_release_manifest(
        path,
        manifest,
    )

    assert path.read_bytes() == before


def test_conflicting_manifest_rewrite_rejected(
    tmp_path,
):
    path = tmp_path / "manifest.json"

    one = build([])

    write_release_manifest(
        path,
        one,
    )

    two = json.loads(
        json.dumps(one)
    )

    two["campaign_id"] = "OTHER"

    with pytest.raises(
        ValueError,
        match="destructive rewrite",
    ):
        write_release_manifest(
            path,
            two,
        )
