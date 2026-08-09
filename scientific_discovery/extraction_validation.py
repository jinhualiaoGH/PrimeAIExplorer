from __future__ import annotations

from kernel.exceptions import ValidationError

from .contracts import ScientificArtifactRef
from .extraction_contracts import DiscoveryObservation


def validate_extraction_inputs(
    *,
    source_artifacts: tuple[ScientificArtifactRef, ...],
    observations: tuple[DiscoveryObservation, ...],
) -> dict[str, ScientificArtifactRef]:
    if not source_artifacts:
        raise ValidationError(
            "candidate extraction requires source artifacts."
        )
    if not observations:
        raise ValidationError(
            "candidate extraction requires observations."
        )

    if any(
        not isinstance(item, ScientificArtifactRef)
        for item in source_artifacts
    ):
        raise ValidationError(
            "source_artifacts must contain ScientificArtifactRef values."
        )
    if any(
        not isinstance(item, DiscoveryObservation)
        for item in observations
    ):
        raise ValidationError(
            "observations must contain DiscoveryObservation values."
        )

    artifact_map = {
        item.artifact_sha256: item
        for item in source_artifacts
    }

    if len(artifact_map) != len(source_artifacts):
        raise ValidationError(
            "source artifact SHA values must be unique."
        )

    observation_ids = [
        item.observation_id
        for item in observations
    ]
    if len(observation_ids) != len(set(observation_ids)):
        raise ValidationError(
            "observation IDs must be unique."
        )

    observation_hashes = [
        item.observation_sha256
        for item in observations
    ]
    if len(observation_hashes) != len(set(observation_hashes)):
        raise ValidationError(
            "observations must be scientifically unique."
        )

    unknown = {
        item.artifact_sha256
        for item in observations
    } - set(artifact_map)

    if unknown:
        raise ValidationError(
            "observation references source artifact outside provenance."
        )

    return artifact_map
