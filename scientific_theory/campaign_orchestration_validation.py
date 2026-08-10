from __future__ import annotations

from .campaign_orchestration_contracts import (
    CampaignExperimentState,
    ScientificCampaignRecord,
    ScientificCampaignState,
)


def validate_scientific_campaign_record(
    campaign: ScientificCampaignRecord,
) -> None:
    ids = [item.experiment_id for item in campaign.experiments]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate experiment_id in campaign.")

    id_set = set(ids)
    for item in campaign.experiments:
        if not set(item.depends_on).issubset(id_set):
            raise ValueError("unknown experiment dependency.")
        if (
            item.state is CampaignExperimentState.EVIDENCE_RETURNED
            and (
                item.evidence_id is None
                or item.evidence_sha256 is None
                or item.execution_id is None
            )
        ):
            raise ValueError("evidence-returned experiment lacks provenance fields.")

    previous = None
    hashes = set()
    for index, event in enumerate(campaign.events, start=1):
        if event.sequence != index:
            raise ValueError("campaign event sequence is not contiguous.")
        if event.parent_event_sha256 != previous:
            raise ValueError("campaign event hash-chain is broken.")
        if event.event_sha256 in hashes:
            raise ValueError("duplicate campaign event hash.")
        if event.campaign_id != campaign.campaign_id:
            raise ValueError("campaign event campaign_id mismatch.")
        hashes.add(event.event_sha256)
        previous = event.event_sha256

    evidence_ids = [item.evidence_id for item in campaign.feedback]
    if len(evidence_ids) != len(set(evidence_ids)):
        raise ValueError("duplicate routed evidence_id.")

    known_evidence = {
        item.evidence_id: item
        for item in campaign.experiments
        if item.evidence_id is not None
    }
    for feedback in campaign.feedback:
        if feedback.evidence_id not in known_evidence:
            raise ValueError("feedback references unknown evidence.")
        experiment = known_evidence[feedback.evidence_id]
        if feedback.experiment_id != experiment.experiment_id:
            raise ValueError("feedback experiment_id mismatch.")
        if feedback.evidence_sha256 != experiment.evidence_sha256:
            raise ValueError("feedback evidence_sha256 mismatch.")

    if (
        campaign.state is ScientificCampaignState.COMPLETED
        and any(
            item.state not in {
                CampaignExperimentState.EVIDENCE_RETURNED,
                CampaignExperimentState.SKIPPED,
                CampaignExperimentState.FAILED,
            }
            for item in campaign.experiments
        )
    ):
        raise ValueError("completed campaign contains non-terminal experiment.")


def validate_n10_public_api(module: object) -> None:
    required = (
        "ScientificCampaignState",
        "CampaignExperimentState",
        "EvidenceFeedbackRoute",
        "ScientificCampaignEventKind",
        "ScientificCampaignPolicy",
        "CampaignExperiment",
        "EvidenceFeedbackRecord",
        "ScientificCampaignEvent",
        "ScientificCampaignRecord",
        "ScientificCampaignMetrics",
        "CampaignAdvanceResult",
        "ScientificCampaignEngine",
        "validate_scientific_campaign_record",
        "validate_n10_public_api",
    )

    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        raise AttributeError(
            "N10 public API missing: " + ", ".join(missing)
        )
