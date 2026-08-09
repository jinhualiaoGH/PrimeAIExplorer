from __future__ import annotations

from kernel.exceptions import ValidationError

from .checkpoint_backend import CampaignStateBackend
from .identity import sha256_json
from .state_contracts import (
    CampaignCheckpoint,
    CampaignStateSnapshot,
)
from .state_serialization import (
    state_from_json_bytes,
    state_json_bytes,
)


class DurableCampaignStateBridge:
    def save(
        self,
        *,
        state: CampaignStateSnapshot,
        backend: CampaignStateBackend,
    ) -> CampaignCheckpoint:
        if not isinstance(state, CampaignStateSnapshot):
            raise ValidationError(
                "state must be CampaignStateSnapshot."
            )
        if not hasattr(backend, "write_bytes"):
            raise ValidationError(
                "backend must implement write_bytes."
            )

        locator = (
            "campaign_state/"
            + state.campaign_sha256
            + "/"
            + state.graph_sha256
            + "/"
            + state.state_sha256
            + ".json"
        )

        backend.write_bytes(
            locator,
            state_json_bytes(state),
        )

        checkpoint_id = (
            "CHK-"
            + sha256_json(
                {
                    "campaign_sha256":
                        state.campaign_sha256,
                    "graph_sha256":
                        state.graph_sha256,
                    "state_sha256":
                        state.state_sha256,
                    "locator":
                        locator,
                }
            )[:20].upper()
        )

        return CampaignCheckpoint(
            checkpoint_id=checkpoint_id,
            campaign_sha256=state.campaign_sha256,
            graph_sha256=state.graph_sha256,
            state_sha256=state.state_sha256,
            locator=locator,
        )

    def load(
        self,
        *,
        checkpoint: CampaignCheckpoint,
        backend: CampaignStateBackend,
    ) -> CampaignStateSnapshot:
        if not isinstance(checkpoint, CampaignCheckpoint):
            raise ValidationError(
                "checkpoint must be CampaignCheckpoint."
            )
        if not hasattr(backend, "read_bytes"):
            raise ValidationError(
                "backend must implement read_bytes."
            )

        state = state_from_json_bytes(
            backend.read_bytes(checkpoint.locator)
        )

        if (
            state.campaign_sha256
            != checkpoint.campaign_sha256
        ):
            raise ValidationError(
                "checkpoint campaign SHA mismatch."
            )
        if state.graph_sha256 != checkpoint.graph_sha256:
            raise ValidationError(
                "checkpoint graph SHA mismatch."
            )
        if state.state_sha256 != checkpoint.state_sha256:
            raise ValidationError(
                "checkpoint state SHA mismatch."
            )

        return state
