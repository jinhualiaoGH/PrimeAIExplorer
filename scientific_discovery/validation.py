from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import (
    DiscoveryCandidateBatch,
    ScientificDiscoveryCandidate,
)


def validate_candidate_batch(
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
            "candidate IDs must be unique within a batch."
        )

    if any(
        not isinstance(item, ScientificDiscoveryCandidate)
        for item in batch.candidates
    ):
        raise ValidationError(
            "batch candidates must be ScientificDiscoveryCandidate values."
        )


def validate_m1_public_api(module) -> None:
    required = (
        "DiscoveryCandidateBatch",
        "DiscoveryCandidateKind",
        "DiscoveryScope",
        "DiscoverySignal",
        "DiscoverySourceRole",
        "ScientificArtifactRef",
        "ScientificDiscoveryCandidate",
        "validate_candidate_batch",
        "validate_m1_public_api",
    )

    exported = getattr(module, "__all__", ())

    for name in required:
        if not hasattr(module, name):
            raise ValidationError(
                f"M1 public API is missing {name}."
            )
        if name not in exported:
            raise ValidationError(
                f"M1 public API does not export {name}."
            )
