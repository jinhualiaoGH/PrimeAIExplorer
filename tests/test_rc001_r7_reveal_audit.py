import pytest

from research_campaigns.rc001.r7_reveal_audit import (
    attach_identity_to_ranking,
    build_pre_reveal_artifact,
    stable_sha256,
    verify_reveal_invariance,
)


def ranking():
    return [
        {
            "rank": 1,
            "blind_id": "B001",
            "mean_score": 0.8,
            "evaluations": 10,
            "passed": 8,
            "failed": 2,
        },
        {
            "rank": 2,
            "blind_id": "B002",
            "mean_score": 0.7,
            "evaluations": 10,
            "passed": 7,
            "failed": 3,
        },
    ]


def manifest():
    return {
        "mappings": [
            {
                "blind_id": "B001",
                "provider": "openai",
                "model": "model-a",
            },
            {
                "blind_id": "B002",
                "provider": "deepseek",
                "model": "model-b",
            },
        ]
    }


def test_pre_reveal_artifact_is_deterministic():
    a = build_pre_reveal_artifact(
        ranking=ranking(),
        pairwise=[],
        uncertainty=[],
    )

    b = build_pre_reveal_artifact(
        ranking=ranking(),
        pairwise=[],
        uncertainty=[],
    )

    assert a == b
    assert len(a["analysis_sha256"]) == 64


def test_stable_sha256_is_order_independent_for_dict():
    a = stable_sha256(
        {
            "a": 1,
            "b": 2,
        }
    )

    b = stable_sha256(
        {
            "b": 2,
            "a": 1,
        }
    )

    assert a == b


def test_attach_identity_after_reveal():
    result = attach_identity_to_ranking(
        ranking(),
        manifest(),
    )

    assert result[0]["provider"] == "openai"
    assert result[0]["model"] == "model-a"

    assert result[0]["mean_score"] == 0.8
    assert result[0]["rank"] == 1


def test_missing_identity_rejected():
    broken = {
        "mappings": []
    }

    with pytest.raises(
        ValueError,
        match="Missing reveal identity",
    ):
        attach_identity_to_ranking(
            ranking(),
            broken,
        )


def test_reveal_invariance_passes():
    before = ranking()

    after = attach_identity_to_ranking(
        before,
        manifest(),
    )

    audit = verify_reveal_invariance(
        pre_reveal_ranking=before,
        post_reveal_ranking=after,
    )

    assert audit["invariant"] is True

    assert (
        audit["pre_reveal_sha256"]
        == audit["post_reveal_sha256"]
    )


def test_reveal_invariance_detects_score_change():
    before = ranking()

    after = attach_identity_to_ranking(
        before,
        manifest(),
    )

    after[0]["mean_score"] = 0.9

    with pytest.raises(
        ValueError,
        match="Reveal altered",
    ):
        verify_reveal_invariance(
            pre_reveal_ranking=before,
            post_reveal_ranking=after,
        )


def test_reveal_invariance_detects_rank_change():
    before = ranking()

    after = attach_identity_to_ranking(
        before,
        manifest(),
    )

    after[0]["rank"] = 2

    with pytest.raises(
        ValueError,
        match="Reveal altered",
    ):
        verify_reveal_invariance(
            pre_reveal_ranking=before,
            post_reveal_ranking=after,
        )
