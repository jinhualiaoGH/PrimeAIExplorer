from __future__ import annotations

from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .scientific_memory_contracts import (
    CampaignMemoryRecord,
    MetaLearningSignal,
    MetaLearningSignalKind,
    MetaStrategyRecommendation,
    ScientificMemoryEvent,
    ScientificMemoryEventKind,
    ScientificMemoryMetrics,
    ScientificMemoryPolicy,
    ScientificMemorySnapshot,
    ScientificMemoryState,
)


class ScientificMemoryEngine:
    """Retain campaign knowledge and derive truth-neutral meta-learning signals."""

    def empty(self) -> ScientificMemorySnapshot:
        return self._seal(ScientificMemorySnapshot())

    def record_campaign(
        self,
        *,
        memory: ScientificMemorySnapshot,
        campaign_id: str,
        campaign_sha256: str,
        strategy_sha256: str,
        experiment_count: int,
        evidence_returned_count: int,
        feedback_count: int,
        committed_cost: float,
        theory_routes: tuple[str, ...] = (),
        tags: tuple[str, ...] = (),
        metadata: dict[str, str] | None = None,
        policy: ScientificMemoryPolicy | None = None,
        reason: str = "campaign recorded in cross-campaign memory",
    ) -> ScientificMemorySnapshot:
        policy = policy or ScientificMemoryPolicy()

        if campaign_id in memory.campaign_map():
            raise ValueError(f"campaign already recorded: {campaign_id}")

        if (
            policy.maximum_records is not None
            and len(memory.campaigns) >= policy.maximum_records
        ):
            raise ValueError("memory exceeds policy.maximum_records.")

        record = CampaignMemoryRecord(
            campaign_id=campaign_id,
            campaign_sha256=campaign_sha256,
            strategy_sha256=strategy_sha256,
            experiment_count=experiment_count,
            evidence_returned_count=evidence_returned_count,
            feedback_count=feedback_count,
            committed_cost=float(committed_cost),
            theory_routes=tuple(sorted(theory_routes)),
            tags=tuple(sorted(tags)),
            metadata=tuple(sorted((metadata or {}).items())),
        )

        updated = tuple(
            sorted((*memory.campaigns, record), key=lambda item: item.campaign_id)
        )

        return self._append_event(
            ScientificMemorySnapshot(
                campaigns=updated,
                signals=memory.signals,
                events=memory.events,
            ),
            kind=ScientificMemoryEventKind.CAMPAIGN_RECORDED,
            subject_id=campaign_id,
            detail=reason,
        )

    def validate_campaign_memory(
        self,
        *,
        memory: ScientificMemorySnapshot,
        campaign_id: str,
        reason: str = "campaign memory validated",
    ) -> ScientificMemorySnapshot:
        record = self._require_campaign(memory, campaign_id)
        if record.state is ScientificMemoryState.RETIRED:
            raise ValueError("retired campaign memory cannot be validated.")
        updated_record = replace(record, state=ScientificMemoryState.VALIDATED)
        return self._append_event(
            replace(
                memory,
                campaigns=self._replace_campaign(memory.campaigns, updated_record),
            ),
            kind=ScientificMemoryEventKind.MEMORY_VALIDATED,
            subject_id=campaign_id,
            detail=reason,
        )

    def retire_campaign_memory(
        self,
        *,
        memory: ScientificMemorySnapshot,
        campaign_id: str,
        reason: str,
    ) -> ScientificMemorySnapshot:
        record = self._require_campaign(memory, campaign_id)
        if record.state is ScientificMemoryState.RETIRED:
            raise ValueError("campaign memory already retired.")
        updated_record = replace(record, state=ScientificMemoryState.RETIRED)
        return self._append_event(
            replace(
                memory,
                campaigns=self._replace_campaign(memory.campaigns, updated_record),
            ),
            kind=ScientificMemoryEventKind.MEMORY_RETIRED,
            subject_id=campaign_id,
            detail=reason,
        )

    def derive_signal(
        self,
        *,
        memory: ScientificMemorySnapshot,
        signal_id: str,
        kind: MetaLearningSignalKind,
        campaign_ids: tuple[str, ...],
        score: float,
        rationale: str,
        policy: ScientificMemoryPolicy | None = None,
    ) -> ScientificMemorySnapshot:
        policy = policy or ScientificMemoryPolicy()

        if signal_id in memory.signal_map():
            raise ValueError(f"signal already exists: {signal_id}")

        ordered_ids = tuple(sorted(campaign_ids))
        if len(ordered_ids) < policy.minimum_campaigns_for_meta_signal:
            raise ValueError(
                "meta-learning signal lacks minimum campaign support."
            )

        records = [self._require_campaign(memory, cid) for cid in ordered_ids]

        if not policy.allow_retired_in_learning and any(
            record.state is ScientificMemoryState.RETIRED
            for record in records
        ):
            raise ValueError("retired campaign memory excluded by policy.")

        signal = MetaLearningSignal.build(
            signal_id=signal_id,
            kind=kind,
            campaign_ids=ordered_ids,
            score=float(score),
            rationale=rationale,
        )

        return self._append_event(
            replace(
                memory,
                signals=tuple(
                    sorted(
                        (*memory.signals, signal),
                        key=lambda item: item.signal_id,
                    )
                ),
            ),
            kind=ScientificMemoryEventKind.SIGNAL_ADDED,
            subject_id=signal_id,
            detail=f"{kind.value}: {rationale}",
        )

    def information_yield(
        self,
        record: CampaignMemoryRecord,
    ) -> float:
        if record.experiment_count == 0:
            return 0.0
        return record.evidence_returned_count / record.experiment_count

    def resource_efficiency(
        self,
        record: CampaignMemoryRecord,
    ) -> float:
        if record.committed_cost == 0:
            return float(record.evidence_returned_count)
        return record.evidence_returned_count / record.committed_cost

    def recommend_meta_strategy(
        self,
        *,
        memory: ScientificMemorySnapshot,
        minimum_campaigns: int = 2,
        include_retired: bool = False,
    ) -> MetaStrategyRecommendation:
        records = [
            record
            for record in memory.campaigns
            if include_retired or record.state is not ScientificMemoryState.RETIRED
        ]

        if len(records) < minimum_campaigns:
            raise ValueError("insufficient cross-campaign memory for recommendation.")

        ranked = sorted(
            records,
            key=lambda record: (
                -self.information_yield(record),
                -self.resource_efficiency(record),
                record.campaign_id,
            ),
        )

        best_count = max(1, (len(ranked) + 1) // 2)
        best = ranked[:best_count]
        worst = ranked[best_count:]

        preferred_tags = self._majority_values(
            record.tags
            for record in best
        )

        raw_avoid_tags = self._majority_values(
            record.tags
            for record in worst
        )

        avoid_tags = tuple(
            tag
            for tag in raw_avoid_tags
            if tag not in preferred_tags
        )

        preferred_routes = self._majority_values(
            record.theory_routes
            for record in best
        )

        basis_ids = tuple(record.campaign_id for record in ranked)

        rationale = (
            "Cross-campaign recommendation derived from information yield and "
            "resource efficiency; it is a planning signal, not a truth claim."
        )

        payload = {
            "basis_campaign_ids": list(basis_ids),
            "preferred_tags": list(preferred_tags),
            "avoid_tags": list(avoid_tags),
            "preferred_routes": list(preferred_routes),
            "rationale": rationale,
        }

        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()

        return MetaStrategyRecommendation(
            basis_campaign_ids=basis_ids,
            preferred_tags=preferred_tags,
            avoid_tags=avoid_tags,
            preferred_routes=preferred_routes,
            rationale=rationale,
            recommendation_sha256=digest,
        )

    def metrics(
        self,
        memory: ScientificMemorySnapshot,
    ) -> ScientificMemoryMetrics:
        active_records = [
            record
            for record in memory.campaigns
            if record.state is not ScientificMemoryState.RETIRED
        ]
        yields = [self.information_yield(record) for record in active_records]

        return ScientificMemoryMetrics(
            campaign_count=len(memory.campaigns),
            validated_campaign_count=sum(
                record.state is ScientificMemoryState.VALIDATED
                for record in memory.campaigns
            ),
            retired_campaign_count=sum(
                record.state is ScientificMemoryState.RETIRED
                for record in memory.campaigns
            ),
            total_experiments=sum(
                record.experiment_count for record in memory.campaigns
            ),
            total_evidence_returns=sum(
                record.evidence_returned_count for record in memory.campaigns
            ),
            total_feedback_routes=sum(
                record.feedback_count for record in memory.campaigns
            ),
            total_committed_cost=sum(
                record.committed_cost for record in memory.campaigns
            ),
            signal_count=len(memory.signals),
            mean_information_yield=mean(yields) if yields else None,
        )

    def _require_campaign(
        self,
        memory: ScientificMemorySnapshot,
        campaign_id: str,
    ) -> CampaignMemoryRecord:
        try:
            return memory.campaign_map()[campaign_id]
        except KeyError as exc:
            raise KeyError(f"unknown campaign: {campaign_id}") from exc

    @staticmethod
    def _replace_campaign(
        campaigns: tuple[CampaignMemoryRecord, ...],
        updated: CampaignMemoryRecord,
    ) -> tuple[CampaignMemoryRecord, ...]:
        return tuple(
            sorted(
                (
                    updated if item.campaign_id == updated.campaign_id else item
                    for item in campaigns
                ),
                key=lambda item: item.campaign_id,
            )
        )

    @staticmethod
    def _majority_values(
        sequences,
    ) -> tuple[str, ...]:
        counter = Counter(
            value
            for sequence in sequences
            for value in sequence
        )
        if not counter:
            return ()
        max_count = max(counter.values())
        return tuple(
            sorted(
                value for value, count in counter.items()
                if count == max_count
            )
        )

    def _append_event(
        self,
        memory: ScientificMemorySnapshot,
        *,
        kind: ScientificMemoryEventKind,
        subject_id: str,
        detail: str,
    ) -> ScientificMemorySnapshot:
        parent = memory.events[-1].event_sha256 if memory.events else None
        event = ScientificMemoryEvent.build(
            sequence=len(memory.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )
        return self._seal(
            replace(memory, events=(*memory.events, event))
        )

    @staticmethod
    def _seal(
        memory: ScientificMemorySnapshot,
    ) -> ScientificMemorySnapshot:
        payload = {
            "campaigns": [
                {
                    "campaign_id": record.campaign_id,
                    "campaign_sha256": record.campaign_sha256,
                    "strategy_sha256": record.strategy_sha256,
                    "state": record.state.value,
                    "experiment_count": record.experiment_count,
                    "evidence_returned_count": record.evidence_returned_count,
                    "feedback_count": record.feedback_count,
                    "committed_cost": record.committed_cost,
                    "theory_routes": list(record.theory_routes),
                    "tags": list(record.tags),
                    "metadata": list(record.metadata),
                }
                for record in memory.campaigns
            ],
            "signals": [
                {
                    "signal_id": signal.signal_id,
                    "kind": signal.kind.value,
                    "campaign_ids": list(signal.campaign_ids),
                    "score": signal.score,
                    "rationale": signal.rationale,
                    "signal_sha256": signal.signal_sha256,
                }
                for signal in memory.signals
            ],
            "events": [event.event_sha256 for event in memory.events],
        }
        digest = sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        return replace(memory, memory_sha256=digest)

