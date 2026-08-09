from __future__ import annotations

from kernel.exceptions import ValidationError

from .identity import sha256_json
from .observation_adapter import CampaignObservationBatch


def canonical_observation_batch_sha256(
    observation_batch: CampaignObservationBatch,
) -> str:
    """Return the K6 canonical identity of a K5 observation batch.

    K5 guarantees canonical ordering when it creates a batch.  K6 must
    additionally remain invariant when a logically identical batch is
    reconstructed with observations/provenance in a different container
    order.

    The original K5 batch itself is not modified.
    """

    if not isinstance(
        observation_batch,
        CampaignObservationBatch,
    ):
        raise ValidationError(
            "observation_batch must be CampaignObservationBatch."
        )

    observations = tuple(
        sorted(
            observation_batch.observations,
            key=lambda item: (
                item.cell_id,
                item.metric_id,
                item.observation_id,
            ),
        )
    )

    provenance = tuple(
        sorted(
            observation_batch.provenance,
            key=lambda item: (
                item.cell_id,
                item.metric_id,
                item.observation_id,
            ),
        )
    )

    observation_ids = tuple(
        item.observation_id
        for item in observations
    )

    provenance_ids = tuple(
        item.observation_id
        for item in provenance
    )

    if observation_ids != provenance_ids:
        raise ValidationError(
            "K5 observation/provenance inventories do not align."
        )

    payload = {
        "schema_version": "k5.0",
        "study_id": observation_batch.study_id,
        "study_sha256": observation_batch.study_sha256,
        "matrix_id": observation_batch.matrix_id,
        "matrix_sha256": observation_batch.matrix_sha256,
        "campaign_sha256": observation_batch.campaign_sha256,
        "graph_sha256": observation_batch.graph_sha256,
        "state_sha256": observation_batch.state_sha256,
        "observations": [
            item.to_dict()
            if hasattr(item, "to_dict")
            else item.__dict__
            for item in observations
        ],
        "provenance": [
            item.to_dict()
            for item in provenance
        ],
    }

    return sha256_json(payload)
