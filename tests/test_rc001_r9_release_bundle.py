import pytest

from research_campaigns.rc001.r9_release_bundle import (
    BundleArtifact,
    materialize_release_bundle,
)


FP = "c" * 64


def artifact(path, logical, role="evidence"):
    return BundleArtifact(
        logical_path=logical,
        source_path=path,
        role=role,
    )


def materialize(tmp_path, artifacts):
    return materialize_release_bundle(
        output_root=tmp_path / "release",
        campaign_id="RC001",
        scientific_fingerprint_sha256=FP,
        source_commit="commit-x",
        source_tag="tag-x",
        artifacts=artifacts,
    )


def test_materializes_release_bundle(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(
        '{"value":1}\n',
        encoding="utf-8",
    )

    manifest = materialize(
        tmp_path,
        [
            artifact(
                source,
                "evidence/source.json",
            )
        ],
    )

    release = tmp_path / "release"

    assert (
        release
        / "evidence"
        / "source.json"
    ).is_file()

    assert (
        release / "manifest.json"
    ).is_file()

    assert manifest["campaign_id"] == "RC001"


def test_report_is_created_and_manifested(
    tmp_path,
):
    source = tmp_path / "a.txt"
    source.write_text(
        "hello",
        encoding="utf-8",
    )

    manifest = materialize(
        tmp_path,
        [
            artifact(
                source,
                "data/a.txt",
            )
        ],
    )

    assert (
        tmp_path
        / "release"
        / "REPORT.md"
    ).is_file()

    paths = {
        row["path"]
        for row in manifest["artifacts"]
    }

    assert "REPORT.md" in paths


def test_bundle_rerun_is_idempotent(tmp_path):
    source = tmp_path / "a.txt"
    source.write_text(
        "hello",
        encoding="utf-8",
    )

    items = [
        artifact(
            source,
            "data/a.txt",
        )
    ]

    first = materialize(
        tmp_path,
        items,
    )

    second = materialize(
        tmp_path,
        items,
    )

    assert first == second


def test_conflicting_destination_rejected(
    tmp_path,
):
    source = tmp_path / "a.txt"
    source.write_text(
        "original",
        encoding="utf-8",
    )

    items = [
        artifact(
            source,
            "data/a.txt",
        )
    ]

    materialize(
        tmp_path,
        items,
    )

    target = (
        tmp_path
        / "release"
        / "data"
        / "a.txt"
    )

    target.write_text(
        "tampered",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="differs",
    ):
        materialize(
            tmp_path,
            items,
        )


def test_duplicate_logical_path_rejected(
    tmp_path,
):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"

    a.write_text("a", encoding="utf-8")
    b.write_text("b", encoding="utf-8")

    with pytest.raises(
        ValueError,
        match="Duplicate logical path",
    ):
        materialize(
            tmp_path,
            [
                artifact(a, "same.txt"),
                artifact(b, "same.txt"),
            ],
        )


def test_nested_paths_supported(tmp_path):
    source = tmp_path / "nested.txt"
    source.write_text(
        "nested",
        encoding="utf-8",
    )

    materialize(
        tmp_path,
        [
            artifact(
                source,
                "web/pre_reveal/index.html",
            )
        ],
    )

    assert (
        tmp_path
        / "release"
        / "web"
        / "pre_reveal"
        / "index.html"
    ).is_file()
