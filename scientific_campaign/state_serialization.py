from __future__ import annotations

import json

from kernel.exceptions import ValidationError

from .execution_contracts import (
    AttemptStatus,
    DispatchResult,
    ExecutionStatus,
    NodeExecutionOutcome,
)
from .state_contracts import (
    CampaignStateSnapshot,
    CampaignStateStatus,
)


def state_json_bytes(
    state: CampaignStateSnapshot,
) -> bytes:
    if not isinstance(state, CampaignStateSnapshot):
        raise ValidationError(
            "state must be CampaignStateSnapshot."
        )

    return (
        json.dumps(
            state.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        + "\n"
    ).encode("utf-8")


def state_from_json_bytes(
    data: bytes,
) -> CampaignStateSnapshot:
    if not isinstance(data, (bytes, bytearray)):
        raise ValidationError(
            "state payload must be bytes."
        )

    try:
        payload = json.loads(bytes(data).decode("utf-8"))
    except Exception as exc:
        raise ValidationError(
            "invalid campaign state JSON payload."
        ) from exc

    try:
        outcomes = []

        for item in payload["outcomes"]:
            attempts = tuple(
                DispatchResult(
                    node_id=attempt["node_id"],
                    run_id=attempt["run_id"],
                    attempt=attempt["attempt"],
                    status=AttemptStatus(
                        attempt["status"]
                    ),
                    result_sha256=attempt.get(
                        "result_sha256"
                    ),
                    error_type=attempt.get(
                        "error_type"
                    ),
                    error_message=attempt.get(
                        "error_message"
                    ),
                    duration_seconds=attempt.get(
                        "duration_seconds",
                        0.0,
                    ),
                    metadata=attempt.get(
                        "metadata",
                        {},
                    ),
                )
                for attempt in item.get("attempts", [])
            )

            outcomes.append(
                NodeExecutionOutcome(
                    node_id=item["node_id"],
                    run_id=item["run_id"],
                    ordinal=item["ordinal"],
                    wave_index=item["wave_index"],
                    status=ExecutionStatus(
                        item["status"]
                    ),
                    attempts=attempts,
                    terminal_result_sha256=item.get(
                        "terminal_result_sha256"
                    ),
                    blocked_by=tuple(
                        item.get("blocked_by", [])
                    ),
                    reason=item.get("reason"),
                )
            )

        state = CampaignStateSnapshot(
            campaign_id=payload["campaign_id"],
            campaign_sha256=payload["campaign_sha256"],
            graph_sha256=payload["graph_sha256"],
            status=CampaignStateStatus(
                payload["status"]
            ),
            outcomes=tuple(outcomes),
        )
    except Exception as exc:
        if isinstance(exc, ValidationError):
            raise
        raise ValidationError(
            "campaign state payload does not match K4 schema."
        ) from exc

    embedded_sha = payload.get("state_sha256")

    if (
        embedded_sha is not None
        and embedded_sha != state.state_sha256
    ):
        raise ValidationError(
            "campaign state SHA verification failed."
        )

    return state
