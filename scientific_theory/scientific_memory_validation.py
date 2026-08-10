from __future__ import annotations

from .scientific_memory_contracts import (
    ScientificMemorySnapshot,
)


def validate_scientific_memory_snapshot(
    memory: ScientificMemorySnapshot,
) -> None:
    campaign_ids = [record.campaign_id for record in memory.campaigns]
    if len(campaign_ids) != len(set(campaign_ids)):
        raise ValueError("duplicate campaign_id in scientific memory.")

    signal_ids = [signal.signal_id for signal in memory.signals]
    if len(signal_ids) != len(set(signal_ids)):
        raise ValueError("duplicate signal_id in scientific memory.")

    known_campaigns = set(campaign_ids)
    for signal in memory.signals:
        if not set(signal.campaign_ids).issubset(known_campaigns):
            raise ValueError("meta-learning signal references unknown campaign.")

    previous = None
    hashes = set()
    for index, event in enumerate(memory.events, start=1):
        if event.sequence != index:
            raise ValueError("scientific memory event sequence is not contiguous.")
        if event.parent_event_sha256 != previous:
            raise ValueError("scientific memory event hash-chain is broken.")
        if event.event_sha256 in hashes:
            raise ValueError("duplicate scientific memory event hash.")
        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n11_public_api(module: object) -> None:
    required = (
        "ScientificMemoryState",
        "MetaLearningSignalKind",
        "ScientificMemoryEventKind",
        "ScientificMemoryPolicy",
        "CampaignMemoryRecord",
        "MetaLearningSignal",
        "ScientificMemoryEvent",
        "ScientificMemorySnapshot",
        "ScientificMemoryMetrics",
        "MetaStrategyRecommendation",
        "ScientificMemoryEngine",
        "validate_scientific_memory_snapshot",
        "validate_n11_public_api",
    )

    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        raise AttributeError(
            "N11 public API missing: " + ", ".join(missing)
        )
