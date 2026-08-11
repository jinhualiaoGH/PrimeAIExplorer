import json

from research_campaigns.rc001.r8_observatory import (
    render_observatory_html,
    write_observatory_bundle,
)


def test_pre_reveal_html_has_no_identity():
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "sealed",
        "scientific_fingerprint_sha256": "a" * 64,
        "ranking": [
            {
                "rank": 1,
                "blind_id": "blind-a",
                "mean_score": 0.8,
            }
        ],
    }

    text = render_observatory_html(publication)

    assert "blind-a" in text
    assert "<th>Provider</th>" not in text
    assert "<th>Model</th>" not in text


def test_post_reveal_html_contains_identity():
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "revealed",
        "scientific_fingerprint_sha256": "a" * 64,
        "ranking": [
            {
                "rank": 1,
                "blind_id": "blind-a",
                "mean_score": 0.8,
                "provider": "provider-x",
                "model": "model-y",
            }
        ],
    }

    text = render_observatory_html(publication)

    assert "provider-x" in text
    assert "model-y" in text


def test_bundle_is_deterministic(tmp_path):
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "sealed",
        "scientific_fingerprint_sha256": "b" * 64,
        "ranking": [],
        "pairwise": [],
        "uncertainty": [],
    }

    first = write_observatory_bundle(
        output_root=tmp_path,
        publication=publication,
    )

    second = write_observatory_bundle(
        output_root=tmp_path,
        publication=publication,
    )

    assert first == second

    loaded = json.loads(
        (tmp_path / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    assert loaded == first


def test_pre_reveal_bundle_contains_no_secret_identity(
    tmp_path,
):
    secret_provider = "ULTRA-SECRET-PROVIDER-847291"
    secret_model = "ULTRA-SECRET-MODEL-593104"

    publication = {
        "campaign_id": "RC001",
        "reveal_state": "sealed",
        "scientific_fingerprint_sha256": "c" * 64,
        "ranking": [
            {
                "rank": 1,
                "blind_id": "blind-a",
                "mean_score": 0.91,
            }
        ],
        "pairwise": [],
        "uncertainty": [],
    }

    write_observatory_bundle(
        output_root=tmp_path,
        publication=publication,
    )

    for path in tmp_path.rglob("*"):
        if not path.is_file():
            continue

        payload = path.read_bytes()

        assert secret_provider.encode() not in payload
        assert secret_model.encode() not in payload


def test_pre_reveal_html_does_not_serialize_hidden_identity():
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "sealed",
        "scientific_fingerprint_sha256": "d" * 64,
        "ranking": [
            {
                "rank": 1,
                "blind_id": "blind-a",
                "mean_score": 0.75,
                "metadata": {
                    "display_note": "blinded candidate"
                },
            }
        ],
    }

    text = render_observatory_html(publication)

    lowered = text.lower()

    assert "provider-x" not in lowered
    assert "model-y" not in lowered
    assert "secret-provider" not in lowered
    assert "secret-model" not in lowered


def test_manifest_hashes_match_actual_artifacts(tmp_path):
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "sealed",
        "scientific_fingerprint_sha256": "e" * 64,
        "ranking": [],
        "pairwise": [],
        "uncertainty": [],
    }

    manifest = write_observatory_bundle(
        output_root=tmp_path,
        publication=publication,
    )

    import hashlib

    for name in (
        "publication.json",
        "index.html",
    ):
        payload = (tmp_path / name).read_bytes()

        actual = hashlib.sha256(payload).hexdigest()

        assert (
            manifest["files"][name]["sha256"]
            == actual
        )

        assert (
            manifest["files"][name]["bytes"]
            == len(payload)
        )


def test_post_reveal_bundle_exposes_authorized_identity(
    tmp_path,
):
    publication = {
        "campaign_id": "RC001",
        "reveal_state": "revealed",
        "scientific_fingerprint_sha256": "f" * 64,
        "ranking": [
            {
                "rank": 1,
                "blind_id": "blind-a",
                "mean_score": 0.95,
                "provider": "AUTHORIZED-PROVIDER",
                "model": "AUTHORIZED-MODEL",
            }
        ],
        "pairwise": [],
        "uncertainty": [],
    }

    write_observatory_bundle(
        output_root=tmp_path,
        publication=publication,
    )

    html_text = (
        tmp_path / "index.html"
    ).read_text(
        encoding="utf-8"
    )

    json_text = (
        tmp_path / "publication.json"
    ).read_text(
        encoding="utf-8"
    )

    assert "AUTHORIZED-PROVIDER" in html_text
    assert "AUTHORIZED-MODEL" in html_text

    assert "AUTHORIZED-PROVIDER" in json_text
    assert "AUTHORIZED-MODEL" in json_text
