from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .r6_blinded_evaluation import EvaluationRecord


@dataclass(frozen=True)
class BlindAggregate:
    blind_id: str
    evaluations: int
    mean_score: float
    passed: int
    failed: int


@dataclass(frozen=True)
class PairwiseComparison:
    left_blind_id: str
    right_blind_id: str
    paired_cases: int
    left_wins: int
    ties: int
    right_wins: int
    mean_difference: float


def aggregate_by_blind_id(
    evaluations: Iterable[EvaluationRecord],
) -> list[BlindAggregate]:

    grouped: dict[str, list[EvaluationRecord]] = {}

    for row in evaluations:
        grouped.setdefault(
            row.blind_id,
            [],
        ).append(row)

    output = []

    for blind_id in sorted(grouped):

        rows = grouped[blind_id]
        scores = [float(row.score) for row in rows]

        passed = sum(
            1
            for row in rows
            if row.passed
        )

        failed = len(rows) - passed

        output.append(
            BlindAggregate(
                blind_id=blind_id,
                evaluations=len(rows),
                mean_score=(
                    sum(scores) / len(scores)
                    if scores
                    else 0.0
                ),
                passed=passed,
                failed=failed,
            )
        )

    return output


def pairwise_compare(
    evaluations: Iterable[EvaluationRecord],
    *,
    left_blind_id: str,
    right_blind_id: str,
) -> PairwiseComparison:

    left = {
        row.case_id: float(row.score)
        for row in evaluations
        if row.blind_id == left_blind_id
    }

    right = {
        row.case_id: float(row.score)
        for row in evaluations
        if row.blind_id == right_blind_id
    }

    cases = sorted(
        set(left) & set(right)
    )

    differences = [
        left[case_id] - right[case_id]
        for case_id in cases
    ]

    left_wins = sum(
        1
        for value in differences
        if value > 0
    )

    ties = sum(
        1
        for value in differences
        if value == 0
    )

    right_wins = sum(
        1
        for value in differences
        if value < 0
    )

    return PairwiseComparison(
        left_blind_id=left_blind_id,
        right_blind_id=right_blind_id,
        paired_cases=len(cases),
        left_wins=left_wins,
        ties=ties,
        right_wins=right_wins,
        mean_difference=(
            sum(differences) / len(differences)
            if differences
            else 0.0
        ),
    )


def rank_blind_ids(
    aggregates: Iterable[BlindAggregate],
) -> list[dict]:

    rows = sorted(
        aggregates,
        key=lambda row: (
            -row.mean_score,
            -row.passed,
            row.blind_id,
        ),
    )

    output = []

    for index, row in enumerate(
        rows,
        start=1,
    ):
        output.append(
            {
                "rank": index,
                "blind_id": row.blind_id,
                "mean_score": row.mean_score,
                "evaluations": row.evaluations,
                "passed": row.passed,
                "failed": row.failed,
            }
        )

    return output
