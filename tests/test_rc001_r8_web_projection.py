import pytest

from research_campaigns.rc001.r8_web_projection import (
    project_post_reveal,
    project_pre_reveal,
    verify_web_projection,
)


def test_pre_reveal_projection_is_identity_free():
    publication = {
        "reveal_state": "sealed",
        "ranking": [
            {
                "blind_id": "blind-a",
                "mean_score": 0.75,
            }
        ],
    }

    projection = project_pre_reveal(publication)

    result = verify_web_projection(
        projection,
        allow_identity=False,
    )

    assert result["passed"] is True
    assert result["identity_present"] is False


def test_pre_reveal_projection_rejects_leak():
    publication = {
        "reveal_state": "sealed",
        "ranking": [
            {
                "blind_id": "blind-a",
                "provider": "secret",
            }
        ],
    }

    with pytest.raises(ValueError):
        project_pre_reveal(publication)


def test_post_reveal_identity_allowed():
    publication = {
        "reveal_state": "revealed",
        "ranking": [
            {
                "blind_id": "blind-a",
                "provider": "provider-x",
                "model": "model-y",
            }
        ],
    }

    projection = project_post_reveal(publication)

    result = verify_web_projection(
        projection,
        allow_identity=True,
    )

    assert result["passed"] is True
    assert result["identity_present"] is True


def test_nested_web_identity_leak_is_detected():
    publication = {
        "reveal_state": "sealed",
        "ranking": [
            {
                "blind_id": "blind-a",
                "metadata": {
                    "execution": {
                        "model_name": "SECRET-MODEL"
                    }
                },
            }
        ],
    }

    with pytest.raises(ValueError):
        project_pre_reveal(publication)


def test_identity_in_non_ranking_section_is_detected():
    publication = {
        "reveal_state": "sealed",
        "ranking": [],
        "pairwise": [],
        "uncertainty": [
            {
                "blind_id": "blind-a",
                "metadata": {
                    "provider": "SECRET-PROVIDER"
                },
            }
        ],
    }

    with pytest.raises(ValueError):
        project_pre_reveal(publication)


def test_verify_projection_fails_closed():
    projection = {
        "ranking": [
            {
                "blind_id": "blind-a",
                "provider": "SECRET-PROVIDER",
            }
        ]
    }

    result = verify_web_projection(
        projection,
        allow_identity=False,
    )

    assert result["passed"] is False
    assert result["identity_present"] is True
