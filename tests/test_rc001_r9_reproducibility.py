import json

import pytest

from research_campaigns.rc001.r9_release_bundle import (
    BundleArtifact,
    materialize_release_bundle,
)

from research_campaigns.rc001.r9_reproducibility import (
    verify_release_bundle,
    verify_reveal_pair,
    verify_source_provenance,
)


FP = "d" * 64


def make_release(tmp_path):
    source = tmp_path / "evidence.json"

    source.write_text(
        '{"result":"ok"}\n',
        encoding="utf-8",
    )

    root = tmp_path / "release"

    manifest = materialize_release_bundle(
        output_root=root,
        campaign_id="RC001",
        scientific_fingerprint_sha256=FP,
        source_commit="abc123",
        source_tag="rc001-r8",
        artifacts=[
            BundleArtifact(
                logical_path="evidence/result.json",
                source_path=source,
                role="scientific_evidence",
            )
        ],
    )

    return root, manifest


def test_verify_release_bundle(tmp_path):
    root, _ = make_release(tmp_path)

    result = verify_release_bundle(root)

    assert result["passed"] is True
    assert result["artifacts_verified"] == 2
    assert (
        result[
            "scientific_fingerprint_sha256"
        ]
        == FP
    )


def test_tamper_is_detected(tmp_path):
    root, _ = make_release(tmp_path)

    (
        root
        / "evidence"
        / "result.json"
    ).write_text(
        "tampered",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="mismatch",
    ):
        verify_release_bundle(root)


def test_source_provenance_passes(tmp_path):
    _, manifest = make_release(tmp_path)

    result = verify_source_provenance(
        manifest,
        expected_commit="abc123",
        expected_tag="rc001-r8",
    )

    assert result["passed"] is True


def test_source_provenance_detects_difference(
    tmp_path,
):
    _, manifest = make_release(tmp_path)

    result = verify_source_provenance(
        manifest,
        expected_commit="WRONG",
        expected_tag="rc001-r8",
    )

    assert result["passed"] is False


def test_reveal_pair_passes():
    result = verify_reveal_pair(
        pre_reveal_publication={
            "reveal_state": "sealed",
            "scientific_fingerprint_sha256": FP,
        },
        post_reveal_publication={
            "reveal_state": "revealed",
            "scientific_fingerprint_sha256": FP,
        },
    )

    assert result["passed"] is True


def test_reveal_pair_detects_fingerprint_change():
    with pytest.raises(
        ValueError,
        match="differs",
    ):
        verify_reveal_pair(
            pre_reveal_publication={
                "reveal_state": "sealed",
                "scientific_fingerprint_sha256":
                    "a" * 64,
            },
            post_reveal_publication={
                "reveal_state": "revealed",
                "scientific_fingerprint_sha256":
                    "b" * 64,
            },
        )


def test_reveal_pair_validates_states():
    with pytest.raises(
        ValueError,
        match="not sealed",
    ):
        verify_reveal_pair(
            pre_reveal_publication={
                "reveal_state": "revealed",
                "scientific_fingerprint_sha256": FP,
            },
            post_reveal_publication={
                "reveal_state": "revealed",
                "scientific_fingerprint_sha256": FP,
            },
        )
