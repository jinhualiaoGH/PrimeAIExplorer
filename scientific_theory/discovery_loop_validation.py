from __future__ import annotations

from .discovery_loop_contracts import DiscoveryLoopRecord


def validate_discovery_loop_record(loop: DiscoveryLoopRecord) -> None:
    stages = [item.stage for item in loop.stages]

    if len(stages) != len(set(stages)):
        raise ValueError("duplicate discovery stage.")

    decision_ids = [item.decision_id for item in loop.decisions]

    if len(decision_ids) != len(set(decision_ids)):
        raise ValueError("duplicate decision_id.")

    previous = None
    hashes = set()

    for index, event in enumerate(loop.events, start=1):
        if event.sequence != index:
            raise ValueError(
                "discovery loop event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "discovery loop event hash-chain is broken."
            )

        if event.event_sha256 in hashes:
            raise ValueError(
                "duplicate discovery loop event hash."
            )

        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n20_public_api(module: object) -> None:
    required = (
        "DiscoveryLoopState",
        "DiscoveryStage",
        "LoopDecisionKind",
        "DiscoveryLoopEventKind",
        "DiscoveryLoopPolicy",
        "DiscoveryStageRecord",
        "LoopDecision",
        "DiscoveryLoopEvent",
        "DiscoveryLoopRecord",
        "DiscoveryLoopMetrics",
        "DiscoveryLoopClosure",
        "AutonomousDiscoveryLoopEngine",
        "validate_discovery_loop_record",
        "validate_n20_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N20 public API missing: "
            + ", ".join(missing)
        )
