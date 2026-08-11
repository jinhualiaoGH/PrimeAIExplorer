from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .r6_blinded_evaluation import EvaluationRecord


def attach_reveal_identity(
    evaluations: Iterable[EvaluationRecord],
    reveal_manifest: dict,
) -> list[dict]:

    mapping = {
        row["blind_id"]: row
        for row in reveal_manifest["mappings"]
    }

    output = []

    for evaluation in evaluations:

        if evaluation.blind_id not in mapping:
            raise ValueError(
                "Missing reveal mapping for blind_id: "
                f"{evaluation.blind_id}"
            )

        identity = mapping[evaluation.blind_id]

        output.append(
            {
                "blind_id": evaluation.blind_id,
                "case_id": evaluation.case_id,
                "passed": evaluation.passed,
                "score": evaluation.score,
                "evaluator": evaluation.evaluator,
                "evidence_sha256": (
                    evaluation.evidence_sha256
                ),
                "provider": identity["provider"],
                "model": identity["model"],
            }
        )

    return output


def summarize_by_provider(
    revealed_rows: Iterable[dict],
) -> list[dict]:

    grouped = defaultdict(list)

    for row in revealed_rows:
        grouped[
            (
                row["provider"],
                row["model"],
            )
        ].append(
            float(row["score"])
        )

    summary = []

    for (provider, model), scores in sorted(
        grouped.items()
    ):

        summary.append(
            {
                "provider": provider,
                "model": model,
                "evaluations": len(scores),
                "mean_score": (
                    sum(scores) / len(scores)
                    if scores
                    else 0.0
                ),
            }
        )

    return summary
