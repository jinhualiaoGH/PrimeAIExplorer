from research_campaigns.rc001.r6_blinded_evaluation import (
    EvaluationRecord,
)

from research_campaigns.rc001.r6_post_reveal_analysis import (
    attach_reveal_identity,
    summarize_by_provider,
)


def evaluation(
    blind_id,
    case_id,
    score,
):
    return EvaluationRecord(
        blind_id=blind_id,
        case_id=case_id,
        passed=(score == 1.0),
        score=score,
        evaluator="exact",
        evidence_sha256=blind_id * 8,
    )


def manifest():
    return {
        "mappings": [
            {
                "blind_id": "B001",
                "provider": "openai",
                "model": "model-a",
                "sealed_sha256": "a" * 64,
            },
            {
                "blind_id": "B002",
                "provider": "deepseek",
                "model": "model-b",
                "sealed_sha256": "b" * 64,
            },
        ]
    }


def test_reveal_does_not_change_evaluation():
    original = [
        evaluation(
            "B001",
            "CASE-1",
            1.0,
        )
    ]

    revealed = attach_reveal_identity(
        original,
        manifest(),
    )

    assert revealed[0]["score"] == original[0].score
    assert revealed[0]["passed"] == original[0].passed
    assert (
        revealed[0]["evidence_sha256"]
        == original[0].evidence_sha256
    )


def test_identity_attached_only_after_reveal():
    original = [
        evaluation(
            "B001",
            "CASE-1",
            1.0,
        )
    ]

    assert not hasattr(
        original[0],
        "provider",
    )

    revealed = attach_reveal_identity(
        original,
        manifest(),
    )

    assert revealed[0]["provider"] == "openai"


def test_missing_reveal_mapping_fails():
    original = [
        evaluation(
            "B999",
            "CASE-1",
            1.0,
        )
    ]

    try:
        attach_reveal_identity(
            original,
            manifest(),
        )
    except ValueError as exc:
        assert "Missing reveal mapping" in str(exc)
    else:
        raise AssertionError(
            "Expected missing mapping failure."
        )


def test_provider_summary():
    rows = attach_reveal_identity(
        [
            evaluation(
                "B001",
                "CASE-1",
                1.0,
            ),
            evaluation(
                "B002",
                "CASE-1",
                0.0,
            ),
        ],
        manifest(),
    )

    summary = summarize_by_provider(rows)

    assert summary == [
        {
            "provider": "deepseek",
            "model": "model-b",
            "evaluations": 1,
            "mean_score": 0.0,
        },
        {
            "provider": "openai",
            "model": "model-a",
            "evaluations": 1,
            "mean_score": 1.0,
        },
    ]
