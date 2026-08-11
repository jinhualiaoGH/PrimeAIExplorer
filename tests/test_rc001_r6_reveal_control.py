import json

import pytest

from research_campaigns.rc001.r6_reveal_control import (
    RevealAuthorization,
    RevealRecord,
    build_reveal_manifest,
    write_reveal_manifest,
)


def authorization():
    return RevealAuthorization(
        campaign_id="RC001",
        authorized_by="RC001_CONTROL",
        reason="Evaluation complete",
    )


def test_build_reveal_manifest_is_deterministic():
    rows = [
        RevealRecord(
            blind_id="B002",
            provider="deepseek",
            model="model-b",
            sealed_sha256="b" * 64,
        ),
        RevealRecord(
            blind_id="B001",
            provider="openai",
            model="model-a",
            sealed_sha256="a" * 64,
        ),
    ]

    a = build_reveal_manifest(
        authorization=authorization(),
        mappings=rows,
    )

    b = build_reveal_manifest(
        authorization=authorization(),
        mappings=reversed(rows),
    )

    assert a == b
    assert len(a["manifest_sha256"]) == 64


def test_duplicate_blind_id_rejected():
    rows = [
        RevealRecord(
            "B001",
            "openai",
            "a",
            "a" * 64,
        ),
        RevealRecord(
            "B001",
            "deepseek",
            "b",
            "b" * 64,
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Duplicate blind_id",
    ):
        build_reveal_manifest(
            authorization=authorization(),
            mappings=rows,
        )


def test_authorization_required():
    auth = RevealAuthorization(
        campaign_id="RC001",
        authorized_by="",
        reason="",
    )

    with pytest.raises(
        ValueError,
        match="authorized_by",
    ):
        build_reveal_manifest(
            authorization=auth,
            mappings=[],
        )


def test_manifest_write_is_idempotent(tmp_path):
    manifest = build_reveal_manifest(
        authorization=authorization(),
        mappings=[],
    )

    path = tmp_path / "reveal.json"

    write_reveal_manifest(
        path,
        manifest,
    )

    first = path.read_bytes()

    write_reveal_manifest(
        path,
        manifest,
    )

    second = path.read_bytes()

    assert first == second


def test_manifest_refuses_conflicting_rewrite(
    tmp_path,
):
    path = tmp_path / "reveal.json"

    one = build_reveal_manifest(
        authorization=authorization(),
        mappings=[],
    )

    path.write_text(
        json.dumps(one),
        encoding="utf-8",
    )

    two = dict(one)
    two["reason"] = "changed"

    with pytest.raises(
        ValueError,
        match="refusing destructive rewrite",
    ):
        write_reveal_manifest(
            path,
            two,
        )
