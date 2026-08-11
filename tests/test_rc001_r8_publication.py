import pytest

from research_campaigns.rc001.r8_publication import (
    build_post_reveal_publication,
    build_pre_reveal_publication,
    verify_scientific_invariance,
)


def sample_ranking():
    return [
        {
            "rank": 1,
            "blind_id": "blind-b",
            "mean_score": 0.8,
        },
        {
            "rank": 2,
            "blind_id": "blind-a",
            "mean_score": 0.6,
        },
    ]


def test_pre_reveal_publication():
    publication = build_pre_reveal_publication(
        campaign_id="RC001",
        ranking=sample_ranking(),
        pairwise=[],
        uncertainty=[],
    )

    assert publication["reveal_state"] == "sealed"
    assert len(
        publication["scientific_fingerprint_sha256"]
    ) == 64


def test_pre_reveal_rejects_identity():
    ranking = sample_ranking()
    ranking[0]["provider"] = "secret-provider"

    with pytest.raises(ValueError):
        build_pre_reveal_publication(
            campaign_id="RC001",
            ranking=ranking,
            pairwise=[],
            uncertainty=[],
        )


def test_post_reveal_preserves_fingerprint():
    pre = build_pre_reveal_publication(
        campaign_id="RC001",
        ranking=sample_ranking(),
        pairwise=[],
        uncertainty=[],
    )

    revealed = [
        {
            **row,
            "provider": "provider-x",
            "model": "model-y",
        }
        for row in sample_ranking()
    ]

    post = build_post_reveal_publication(
        pre_reveal_publication=pre,
        revealed_ranking=revealed,
        reveal_manifest={
            "authorized": True,
        },
        reveal_audit={
            "passed": True,
        },
    )

    result = verify_scientific_invariance(
        pre_reveal_publication=pre,
        post_reveal_publication=post,
    )

    assert result["passed"] is True


def test_nested_identity_is_rejected():
    ranking = sample_ranking()

    ranking[0]["metadata"] = {
        "execution": {
            "provider_name": "ULTRA-SECRET-PROVIDER"
        }
    }

    with pytest.raises(ValueError):
        build_pre_reveal_publication(
            campaign_id="RC001",
            ranking=ranking,
            pairwise=[],
            uncertainty=[],
        )


@pytest.mark.parametrize(
    "identity_key",
    [
        "provider",
        "provider_name",
        "model",
        "model_name",
        "Provider",
        "MODEL_NAME",
    ],
)
def test_identity_keys_are_case_insensitively_rejected(
    identity_key,
):
    ranking = sample_ranking()

    ranking[0][identity_key] = "SECRET-IDENTITY"

    with pytest.raises(ValueError):
        build_pre_reveal_publication(
            campaign_id="RC001",
            ranking=ranking,
            pairwise=[],
            uncertainty=[],
        )
