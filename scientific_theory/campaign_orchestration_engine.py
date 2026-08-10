from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json

from .campaign_orchestration_contracts import (
    CampaignAdvanceResult,
    CampaignExperiment,
    CampaignExperimentState,
    EvidenceFeedbackRecord,
    EvidenceFeedbackRoute,
    ScientificCampaignEvent,
    ScientificCampaignEventKind,
    ScientificCampaignMetrics,
    ScientificCampaignPolicy,
    ScientificCampaignRecord,
    ScientificCampaignState,
)


_TERMINAL_EXPERIMENT_STATES = {
    CampaignExperimentState.EVIDENCE_RETURNED,
    CampaignExperimentState.SKIPPED,
    CampaignExperimentState.FAILED,
}


class ScientificCampaignEngine:
    """Govern multi-experiment scientific campaigns and evidence feedback routing."""

    def register(
        self,
        *,
        campaign_id: str,
        strategy_sha256: str,
        experiments: tuple[CampaignExperiment, ...],
        policy: ScientificCampaignPolicy | None = None,
        reason: str = "scientific campaign registered",
    ) -> ScientificCampaignRecord:
        policy = policy or ScientificCampaignPolicy()

        if not campaign_id or not campaign_id.strip():
            raise ValueError("campaign_id must be non-empty.")
        if not strategy_sha256 or not strategy_sha256.strip():
            raise ValueError("strategy_sha256 must be non-empty.")
        if not experiments:
            raise ValueError("campaign must contain at least one experiment.")

        ordered = tuple(sorted(experiments, key=lambda item: item.experiment_id))
        ids = [item.experiment_id for item in ordered]

        if len(ids) != len(set(ids)):
            raise ValueError("duplicate experiment_id in campaign.")

        id_set = set(ids)
        for item in ordered:
            unknown = set(item.depends_on) - id_set
            if unknown:
                raise ValueError(
                    f"unknown dependencies for {item.experiment_id}: "
                    + ", ".join(sorted(unknown))
                )

        self._assert_acyclic(ordered)

        if (
            policy.maximum_experiments is not None
            and len(ordered) > policy.maximum_experiments
        ):
            raise ValueError("campaign exceeds policy.maximum_experiments.")

        total_cost = sum(item.estimated_cost for item in ordered)
        if (
            policy.maximum_total_cost is not None
            and total_cost > policy.maximum_total_cost
        ):
            raise ValueError("campaign exceeds policy.maximum_total_cost.")

        record = ScientificCampaignRecord(
            campaign_id=campaign_id,
            strategy_sha256=strategy_sha256,
            state=ScientificCampaignState.PLANNED,
            experiments=ordered,
        )

        record = self._refresh_readiness(record)

        return self._append_event(
            record,
            kind=ScientificCampaignEventKind.REGISTERED,
            detail=reason,
        )

    def start(
        self,
        *,
        campaign: ScientificCampaignRecord,
        reason: str = "campaign started",
    ) -> ScientificCampaignRecord:
        if campaign.state is not ScientificCampaignState.PLANNED:
            raise ValueError("only planned campaign can start.")
        updated = replace(campaign, state=ScientificCampaignState.ACTIVE)
        return self._append_event(
            updated,
            kind=ScientificCampaignEventKind.STARTED,
            detail=reason,
        )

    def pause(
        self,
        *,
        campaign: ScientificCampaignRecord,
        policy: ScientificCampaignPolicy | None = None,
        reason: str = "campaign paused",
    ) -> ScientificCampaignRecord:
        policy = policy or ScientificCampaignPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if campaign.state is not ScientificCampaignState.ACTIVE:
            raise ValueError("only active campaign can pause.")
        return self._append_event(
            replace(campaign, state=ScientificCampaignState.PAUSED),
            kind=ScientificCampaignEventKind.PAUSED,
            detail=reason,
        )

    def resume(
        self,
        *,
        campaign: ScientificCampaignRecord,
        policy: ScientificCampaignPolicy | None = None,
        reason: str = "campaign resumed",
    ) -> ScientificCampaignRecord:
        policy = policy or ScientificCampaignPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if campaign.state is not ScientificCampaignState.PAUSED:
            raise ValueError("only paused campaign can resume.")
        return self._append_event(
            replace(campaign, state=ScientificCampaignState.ACTIVE),
            kind=ScientificCampaignEventKind.RESUMED,
            detail=reason,
        )

    def advance(
        self,
        *,
        campaign: ScientificCampaignRecord,
    ) -> CampaignAdvanceResult:
        refreshed = self._refresh_readiness(campaign)
        ready = tuple(
            item.experiment_id
            for item in refreshed.experiments
            if item.state is CampaignExperimentState.READY
        )
        return CampaignAdvanceResult(
            campaign=refreshed,
            ready_experiment_ids=ready,
            metrics=self.metrics(refreshed),
        )

    def dispatch(
        self,
        *,
        campaign: ScientificCampaignRecord,
        experiment_id: str,
        execution_id: str,
        reason: str = "experiment dispatched to governed execution layer",
    ) -> ScientificCampaignRecord:
        if campaign.state is not ScientificCampaignState.ACTIVE:
            raise ValueError("campaign must be active to dispatch experiments.")
        item = self._require_experiment(campaign, experiment_id)
        if item.state is not CampaignExperimentState.READY:
            raise ValueError("only ready experiment can be dispatched.")
        if not execution_id or not execution_id.strip():
            raise ValueError("execution_id must be non-empty.")

        updated_item = replace(
            item,
            state=CampaignExperimentState.DISPATCHED,
            execution_id=execution_id,
        )
        updated = replace(
            campaign,
            experiments=self._replace_experiment(campaign.experiments, updated_item),
        )
        return self._append_event(
            updated,
            kind=ScientificCampaignEventKind.EXPERIMENT_DISPATCHED,
            detail=f"{experiment_id}->{execution_id}: {reason}",
        )

    def ingest_evidence(
        self,
        *,
        campaign: ScientificCampaignRecord,
        experiment_id: str,
        execution_id: str,
        evidence_id: str,
        evidence_sha256: str,
        reason: str = "returned evidence ingested",
    ) -> ScientificCampaignRecord:
        item = self._require_experiment(campaign, experiment_id)

        if item.state is not CampaignExperimentState.DISPATCHED:
            raise ValueError("evidence may only be ingested for dispatched experiment.")
        if item.execution_id != execution_id:
            raise ValueError("execution_id does not match dispatched execution.")
        if any(feedback.evidence_id == evidence_id for feedback in campaign.feedback):
            raise ValueError("evidence_id already used in campaign.")
        if any(
            experiment.evidence_id == evidence_id
            for experiment in campaign.experiments
            if experiment.evidence_id is not None
        ):
            raise ValueError("duplicate evidence_id in campaign.")

        updated_item = replace(
            item,
            state=CampaignExperimentState.EVIDENCE_RETURNED,
            evidence_id=evidence_id,
            evidence_sha256=evidence_sha256,
        )
        updated = replace(
            campaign,
            experiments=self._replace_experiment(campaign.experiments, updated_item),
        )
        updated = self._append_event(
            updated,
            kind=ScientificCampaignEventKind.EVIDENCE_INGESTED,
            detail=f"{experiment_id}:{evidence_id}: {reason}",
        )
        return self._refresh_readiness(updated)

    def route_feedback(
        self,
        *,
        campaign: ScientificCampaignRecord,
        evidence_id: str,
        route: EvidenceFeedbackRoute,
        rationale: str,
    ) -> ScientificCampaignRecord:
        if any(item.evidence_id == evidence_id for item in campaign.feedback):
            raise ValueError("evidence already routed.")

        experiment = next(
            (
                item
                for item in campaign.experiments
                if item.evidence_id == evidence_id
            ),
            None,
        )
        if experiment is None:
            raise KeyError(f"unknown evidence_id: {evidence_id}")
        if experiment.evidence_sha256 is None:
            raise ValueError("campaign evidence lacks evidence_sha256.")

        feedback = EvidenceFeedbackRecord.build(
            evidence_id=evidence_id,
            experiment_id=experiment.experiment_id,
            evidence_sha256=experiment.evidence_sha256,
            route=route,
            rationale=rationale,
        )
        updated = replace(
            campaign,
            feedback=tuple(
                sorted(
                    (*campaign.feedback, feedback),
                    key=lambda item: item.evidence_id,
                )
            ),
        )
        return self._append_event(
            updated,
            kind=ScientificCampaignEventKind.FEEDBACK_ROUTED,
            detail=(
                f"{evidence_id}->{route.value}: {rationale}"
            ),
        )

    def mark_failed(
        self,
        *,
        campaign: ScientificCampaignRecord,
        experiment_id: str,
        reason: str,
    ) -> ScientificCampaignRecord:
        item = self._require_experiment(campaign, experiment_id)
        if item.state is not CampaignExperimentState.DISPATCHED:
            raise ValueError("only dispatched experiment can fail.")
        updated_item = replace(item, state=CampaignExperimentState.FAILED)
        updated = replace(
            campaign,
            experiments=self._replace_experiment(campaign.experiments, updated_item),
        )
        updated = self._append_event(
            updated,
            kind=ScientificCampaignEventKind.EXPERIMENT_FAILED,
            detail=f"{experiment_id}: {reason}",
        )
        return self._refresh_readiness(updated)

    def skip(
        self,
        *,
        campaign: ScientificCampaignRecord,
        experiment_id: str,
        reason: str,
    ) -> ScientificCampaignRecord:
        item = self._require_experiment(campaign, experiment_id)
        if item.state not in {
            CampaignExperimentState.PENDING,
            CampaignExperimentState.READY,
        }:
            raise ValueError("only pending or ready experiment can be skipped.")
        updated_item = replace(item, state=CampaignExperimentState.SKIPPED)
        updated = replace(
            campaign,
            experiments=self._replace_experiment(campaign.experiments, updated_item),
        )
        updated = self._append_event(
            updated,
            kind=ScientificCampaignEventKind.EXPERIMENT_SKIPPED,
            detail=f"{experiment_id}: {reason}",
        )
        return self._refresh_readiness(updated)

    def evaluate_stop(
        self,
        *,
        campaign: ScientificCampaignRecord,
        policy: ScientificCampaignPolicy | None = None,
    ) -> ScientificCampaignRecord:
        policy = policy or ScientificCampaignPolicy()
        if campaign.state not in {
            ScientificCampaignState.ACTIVE,
            ScientificCampaignState.PAUSED,
        }:
            return campaign

        metrics = self.metrics(campaign)

        if (
            policy.stop_when_all_terminal
            and metrics.terminal_count == metrics.experiment_count
            and metrics.evidence_returned_count >= policy.minimum_evidence_returns
        ):
            return self._append_event(
                replace(campaign, state=ScientificCampaignState.COMPLETED),
                kind=ScientificCampaignEventKind.COMPLETED,
                detail="campaign completed under governed stopping criteria",
            )

        return campaign

    def stop(
        self,
        *,
        campaign: ScientificCampaignRecord,
        reason: str,
    ) -> ScientificCampaignRecord:
        if campaign.state not in {
            ScientificCampaignState.ACTIVE,
            ScientificCampaignState.PAUSED,
        }:
            raise ValueError("only active or paused campaign can be stopped.")
        return self._append_event(
            replace(campaign, state=ScientificCampaignState.STOPPED),
            kind=ScientificCampaignEventKind.STOPPED,
            detail=reason,
        )

    def cancel(
        self,
        *,
        campaign: ScientificCampaignRecord,
        reason: str,
    ) -> ScientificCampaignRecord:
        if campaign.state in {
            ScientificCampaignState.COMPLETED,
            ScientificCampaignState.CANCELLED,
        }:
            raise ValueError("completed/cancelled campaign cannot be cancelled.")
        return self._append_event(
            replace(campaign, state=ScientificCampaignState.CANCELLED),
            kind=ScientificCampaignEventKind.CANCELLED,
            detail=reason,
        )

    def metrics(
        self,
        campaign: ScientificCampaignRecord,
    ) -> ScientificCampaignMetrics:
        terminal = sum(
            item.state in _TERMINAL_EXPERIMENT_STATES
            for item in campaign.experiments
        )
        count = len(campaign.experiments)
        return ScientificCampaignMetrics(
            experiment_count=count,
            ready_count=sum(
                item.state is CampaignExperimentState.READY
                for item in campaign.experiments
            ),
            dispatched_count=sum(
                item.state is CampaignExperimentState.DISPATCHED
                for item in campaign.experiments
            ),
            evidence_returned_count=sum(
                item.state is CampaignExperimentState.EVIDENCE_RETURNED
                for item in campaign.experiments
            ),
            terminal_count=terminal,
            feedback_count=len(campaign.feedback),
            committed_cost=sum(
                item.estimated_cost
                for item in campaign.experiments
                if item.state in {
                    CampaignExperimentState.DISPATCHED,
                    CampaignExperimentState.EVIDENCE_RETURNED,
                    CampaignExperimentState.FAILED,
                }
            ),
            completed_fraction=(terminal / count) if count else 0.0,
        )

    def _refresh_readiness(
        self,
        campaign: ScientificCampaignRecord,
    ) -> ScientificCampaignRecord:
        experiment_map = campaign.experiment_map()
        changed = []

        for item in campaign.experiments:
            updated = item
            if item.state in {
                CampaignExperimentState.PENDING,
                CampaignExperimentState.READY,
            }:
                dependencies_terminal = all(
                    experiment_map[dependency].state
                    in _TERMINAL_EXPERIMENT_STATES
                    for dependency in item.depends_on
                )
                desired = (
                    CampaignExperimentState.READY
                    if dependencies_terminal
                    else CampaignExperimentState.PENDING
                )
                updated = replace(item, state=desired)
            changed.append(updated)

        return self._seal(
            replace(
                campaign,
                experiments=tuple(
                    sorted(changed, key=lambda item: item.experiment_id)
                ),
            )
        )

    def _require_experiment(
        self,
        campaign: ScientificCampaignRecord,
        experiment_id: str,
    ) -> CampaignExperiment:
        try:
            return campaign.experiment_map()[experiment_id]
        except KeyError as exc:
            raise KeyError(f"unknown experiment: {experiment_id}") from exc

    @staticmethod
    def _replace_experiment(
        experiments: tuple[CampaignExperiment, ...],
        updated: CampaignExperiment,
    ) -> tuple[CampaignExperiment, ...]:
        return tuple(
            sorted(
                (
                    updated if item.experiment_id == updated.experiment_id else item
                    for item in experiments
                ),
                key=lambda item: item.experiment_id,
            )
        )

    @staticmethod
    def _assert_acyclic(experiments: tuple[CampaignExperiment, ...]) -> None:
        graph = {item.experiment_id: item.depends_on for item in experiments}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(node: str) -> None:
            if node in visiting:
                raise ValueError("campaign dependency graph contains a cycle.")
            if node in visited:
                return
            visiting.add(node)
            for dependency in graph[node]:
                visit(dependency)
            visiting.remove(node)
            visited.add(node)

        for node in graph:
            visit(node)

    def _append_event(
        self,
        campaign: ScientificCampaignRecord,
        *,
        kind: ScientificCampaignEventKind,
        detail: str,
    ) -> ScientificCampaignRecord:
        parent = campaign.events[-1].event_sha256 if campaign.events else None
        event = ScientificCampaignEvent.build(
            sequence=len(campaign.events) + 1,
            kind=kind,
            campaign_id=campaign.campaign_id,
            detail=detail,
            parent_event_sha256=parent,
        )
        return self._seal(
            replace(campaign, events=(*campaign.events, event))
        )

    @staticmethod
    def _seal(
        campaign: ScientificCampaignRecord,
    ) -> ScientificCampaignRecord:
        payload = {
            "campaign_id": campaign.campaign_id,
            "strategy_sha256": campaign.strategy_sha256,
            "state": campaign.state.value,
            "experiments": [
                {
                    "experiment_id": item.experiment_id,
                    "estimated_cost": item.estimated_cost,
                    "depends_on": list(item.depends_on),
                    "state": item.state.value,
                    "execution_id": item.execution_id,
                    "evidence_id": item.evidence_id,
                    "evidence_sha256": item.evidence_sha256,
                    "metadata": list(item.metadata),
                }
                for item in campaign.experiments
            ],
            "feedback": [
                {
                    "evidence_id": item.evidence_id,
                    "experiment_id": item.experiment_id,
                    "evidence_sha256": item.evidence_sha256,
                    "route": item.route.value,
                    "rationale": item.rationale,
                    "feedback_sha256": item.feedback_sha256,
                }
                for item in campaign.feedback
            ],
            "events": [event.event_sha256 for event in campaign.events],
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return replace(campaign, campaign_sha256=digest)
