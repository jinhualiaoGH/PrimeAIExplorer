from research_campaigns.rc001.r6_blinded_evaluation import (
    EvaluationRecord,
)

from research_campaigns.rc001.r7_blinded_comparison import (
    aggregate_by_blind_id,
    pairwise_compare,
    rank_blind_ids,
)


def record(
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
        evidence_sha256=(
            blind_id + case_id
        ),
    )


def sample():
    return [
        record("B001", "C1", 1.0),
        record("B001", "C2", 1.0),
        record("B001", "C3", 0.0),
        record("B002", "C1", 0.0),
        record("B002", "C2", 1.0),
        record("B002", "C3", 0.0),
    ]


def test_aggregate_by_blind_id():
    result = aggregate_by_blind_id(
        sample()
    )

    assert len(result) == 2

    assert result[0].blind_id == "B001"
    assert result[0].evaluations == 3
    assert result[0].passed == 2
    assert result[0].failed == 1
    assert result[0].mean_score == 2 / 3


def test_pairwise_comparison():
    result = pairwise_compare(
        sample(),
        left_blind_id="B001",
        right_blind_id="B002",
    )

    assert result.paired_cases == 3
    assert result.left_wins == 1
    assert result.ties == 2
    assert result.right_wins == 0
    assert result.mean_difference == 1 / 3


def test_pairwise_uses_intersection_only():
    rows = sample() + [
        record("B001", "ONLY-LEFT", 1.0)
    ]

    result = pairwise_compare(
        rows,
        left_blind_id="B001",
        right_blind_id="B002",
    )

    assert result.paired_cases == 3


def test_rank_blind_ids():
    aggregates = aggregate_by_blind_id(
        sample()
    )

    ranking = rank_blind_ids(
        aggregates
    )

    assert ranking[0]["blind_id"] == "B001"
    assert ranking[0]["rank"] == 1

    assert ranking[1]["blind_id"] == "B002"
    assert ranking[1]["rank"] == 2


def test_ranking_tie_break_is_blind_id():
    rows = [
        record("B002", "C1", 1.0),
        record("B001", "C1", 1.0),
    ]

    ranking = rank_blind_ids(
        aggregate_by_blind_id(rows)
    )

    assert [
        row["blind_id"]
        for row in ranking
    ] == [
        "B001",
        "B002",
    ]
