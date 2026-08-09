from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import DiscoveryCandidateBatch


def validate_evaluation_input(
    batch: DiscoveryCandidateBatch,
) -> None:
    if not isinstance(batch, DiscoveryCandidateBatch):
        raise ValidationError(
            "batch must be DiscoveryCandidateBatch."
        )

    candidate_ids = [
        item.candidate_id
        for item in batch.candidates
    ]

    if len(candidate_ids) != len(set(candidate_ids)):
        raise ValidationError(
            "candidate IDs must be unique before evaluation."
        )
