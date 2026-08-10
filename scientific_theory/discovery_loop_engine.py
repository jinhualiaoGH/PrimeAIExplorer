from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json

from .discovery_loop_contracts import (
    DiscoveryLoopClosure,
    DiscoveryLoopEvent,
    DiscoveryLoopEventKind,
    DiscoveryLoopMetrics,
    DiscoveryLoopPolicy,
    DiscoveryLoopRecord,
    DiscoveryLoopState,
    DiscoveryStage,
    DiscoveryStageRecord,
    LoopDecision,
    LoopDecisionKind,
)


class AutonomousDiscoveryLoopEngine:
    STAGE_ORDER = (
        DiscoveryStage.MEMORY,
        DiscoveryStage.THEORY_FORMATION,
        DiscoveryStage.THEORY_COMPETITION,
        DiscoveryStage.THEORY_REFINEMENT,
        DiscoveryStage.EXPERIMENT_STRATEGY,
        DiscoveryStage.CAMPAIGN_ORCHESTRATION,
        DiscoveryStage.EVIDENCE_FEEDBACK,
        DiscoveryStage.META_LEARNING,
        DiscoveryStage.PROGRAM_MISSION_STRATEGY,
        DiscoveryStage.FEDERATED_GLOBAL_STRATEGY,
    )

    def register(
        self,
        *,
        loop_id: str,
        scientific_memory_sha256: str,
        reason: str = "autonomous scientific discovery loop registered",
    ) -> DiscoveryLoopRecord:
        if not loop_id or not loop_id.strip():
            raise ValueError("loop_id must be non-empty.")

        if not scientific_memory_sha256 or not scientific_memory_sha256.strip():
            raise ValueError("scientific_memory_sha256 must be non-empty.")

        loop = DiscoveryLoopRecord(
            loop_id=loop_id,
            scientific_memory_sha256=scientific_memory_sha256,
            state=DiscoveryLoopState.PLANNED,
            cycle_index=1,
            stages=(),
        )

        return self._append_event(
            loop,
            kind=DiscoveryLoopEventKind.REGISTERED,
            subject_id=loop_id,
            detail=reason,
        )

    def start(
        self,
        *,
        loop: DiscoveryLoopRecord,
        reason: str = "autonomous scientific discovery loop started",
    ) -> DiscoveryLoopRecord:
        if loop.state is not DiscoveryLoopState.PLANNED:
            raise ValueError("only planned discovery loop can start.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.ACTIVE),
            kind=DiscoveryLoopEventKind.STARTED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def record_stage(
        self,
        *,
        loop: DiscoveryLoopRecord,
        stage: DiscoveryStage,
        artifact_id: str,
        artifact_sha256: str,
        validated: bool = False,
        evidence_bearing: bool = False,
        metadata: tuple[tuple[str, str], ...] = (),
        policy: DiscoveryLoopPolicy | None = None,
    ) -> DiscoveryLoopRecord:
        policy = policy or DiscoveryLoopPolicy()

        if loop.state is not DiscoveryLoopState.ACTIVE:
            raise ValueError("only active discovery loop can record stages.")

        if stage in loop.stage_map():
            raise ValueError(f"stage already recorded: {stage.value}")

        if policy.require_stage_order:
            expected = self.STAGE_ORDER[len(loop.stages)]
            if stage is not expected:
                raise ValueError(
                    f"expected next stage {expected.value}, got {stage.value}."
                )

        if (
            stage is DiscoveryStage.EVIDENCE_FEEDBACK
            and policy.require_evidence_before_feedback
        ):
            campaign = loop.stage_map().get(
                DiscoveryStage.CAMPAIGN_ORCHESTRATION
            )
            if campaign is None or not campaign.evidence_bearing:
                raise ValueError(
                    "evidence feedback requires an evidence-bearing "
                    "campaign orchestration stage."
                )

        record = DiscoveryStageRecord(
            stage=stage,
            artifact_id=artifact_id,
            artifact_sha256=artifact_sha256,
            validated=validated,
            evidence_bearing=evidence_bearing,
            metadata=metadata,
        )

        candidate = replace(
            loop,
            stages=(*loop.stages, record),
        )

        return self._append_event(
            candidate,
            kind=DiscoveryLoopEventKind.STAGE_RECORDED,
            subject_id=stage.value,
            detail=(
                f"{artifact_id}; validated={validated}; "
                f"evidence_bearing={evidence_bearing}"
            ),
        )

    def record_decision(
        self,
        *,
        loop: DiscoveryLoopRecord,
        decision_id: str,
        kind: LoopDecisionKind,
        rationale: str,
        target_stage: DiscoveryStage | None = None,
    ) -> DiscoveryLoopRecord:
        if loop.state is not DiscoveryLoopState.ACTIVE:
            raise ValueError("only active discovery loop can record decisions.")

        if decision_id in loop.decision_map():
            raise ValueError("duplicate decision_id.")

        decision = LoopDecision.build(
            decision_id=decision_id,
            kind=kind,
            rationale=rationale,
            target_stage=target_stage,
        )

        candidate = replace(
            loop,
            decisions=tuple(
                sorted(
                    (*loop.decisions, decision),
                    key=lambda item: item.decision_id,
                )
            ),
        )

        return self._append_event(
            candidate,
            kind=DiscoveryLoopEventKind.DECISION_RECORDED,
            subject_id=decision_id,
            detail=(
                f"{kind.value}; target="
                f"{target_stage.value if target_stage else 'none'}"
            ),
        )

    def close_cycle(
        self,
        *,
        loop: DiscoveryLoopRecord,
        policy: DiscoveryLoopPolicy | None = None,
        reason: str = "scientific discovery cycle closed",
    ) -> DiscoveryLoopClosure:
        policy = policy or DiscoveryLoopPolicy()

        if loop.state is not DiscoveryLoopState.ACTIVE:
            raise ValueError("only active discovery loop can close a cycle.")

        if tuple(item.stage for item in loop.stages) != self.STAGE_ORDER:
            raise ValueError("all discovery stages must be recorded before close.")

        if policy.require_validation_before_close:
            unvalidated = [
                item.stage.value
                for item in loop.stages
                if not item.validated
            ]
            if unvalidated:
                raise ValueError(
                    "unvalidated stages prevent loop close: "
                    + ", ".join(unvalidated)
                )

        if (
            policy.maximum_cycles is not None
            and loop.cycle_index > policy.maximum_cycles
        ):
            raise ValueError("maximum_cycles exceeded.")

        next_memory_sha256 = self._derive_next_memory_sha256(loop)

        closed = self._append_event(
            loop,
            kind=DiscoveryLoopEventKind.LOOP_CLOSED,
            subject_id=loop.loop_id,
            detail=(
                f"{reason}; next_memory_sha256={next_memory_sha256}"
            ),
        )

        return DiscoveryLoopClosure(
            loop=closed,
            next_memory_sha256=next_memory_sha256,
            metrics=self.metrics(closed, loop_closed=True),
        )

    def start_next_cycle(
        self,
        *,
        closure: DiscoveryLoopClosure,
        policy: DiscoveryLoopPolicy | None = None,
    ) -> DiscoveryLoopRecord:
        policy = policy or DiscoveryLoopPolicy()
        previous = closure.loop

        next_index = previous.cycle_index + 1

        if (
            policy.maximum_cycles is not None
            and next_index > policy.maximum_cycles
        ):
            raise ValueError("maximum_cycles reached.")

        loop = DiscoveryLoopRecord(
            loop_id=previous.loop_id,
            scientific_memory_sha256=closure.next_memory_sha256,
            state=DiscoveryLoopState.ACTIVE,
            cycle_index=next_index,
            stages=(),
            decisions=previous.decisions,
            events=previous.events,
        )

        return self._seal(loop)

    def pause(
        self,
        *,
        loop: DiscoveryLoopRecord,
        policy: DiscoveryLoopPolicy | None = None,
        reason: str = "discovery loop paused",
    ) -> DiscoveryLoopRecord:
        policy = policy or DiscoveryLoopPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if loop.state is not DiscoveryLoopState.ACTIVE:
            raise ValueError("only active discovery loop can pause.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.PAUSED),
            kind=DiscoveryLoopEventKind.PAUSED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        loop: DiscoveryLoopRecord,
        policy: DiscoveryLoopPolicy | None = None,
        reason: str = "discovery loop resumed",
    ) -> DiscoveryLoopRecord:
        policy = policy or DiscoveryLoopPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if loop.state is not DiscoveryLoopState.PAUSED:
            raise ValueError("only paused discovery loop can resume.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.ACTIVE),
            kind=DiscoveryLoopEventKind.RESUMED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def complete(
        self,
        *,
        loop: DiscoveryLoopRecord,
        reason: str = "discovery loop completed",
    ) -> DiscoveryLoopRecord:
        if loop.state not in {
            DiscoveryLoopState.ACTIVE,
            DiscoveryLoopState.PAUSED,
        }:
            raise ValueError("only active/paused loop can complete.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.COMPLETED),
            kind=DiscoveryLoopEventKind.COMPLETED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def stop(
        self,
        *,
        loop: DiscoveryLoopRecord,
        reason: str,
    ) -> DiscoveryLoopRecord:
        if loop.state not in {
            DiscoveryLoopState.ACTIVE,
            DiscoveryLoopState.PAUSED,
        }:
            raise ValueError("only active/paused loop can stop.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.STOPPED),
            kind=DiscoveryLoopEventKind.STOPPED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def cancel(
        self,
        *,
        loop: DiscoveryLoopRecord,
        reason: str,
    ) -> DiscoveryLoopRecord:
        if loop.state in {
            DiscoveryLoopState.COMPLETED,
            DiscoveryLoopState.CANCELLED,
        }:
            raise ValueError("completed/cancelled loop cannot be cancelled.")

        return self._append_event(
            replace(loop, state=DiscoveryLoopState.CANCELLED),
            kind=DiscoveryLoopEventKind.CANCELLED,
            subject_id=loop.loop_id,
            detail=reason,
        )

    def metrics(
        self,
        loop: DiscoveryLoopRecord,
        *,
        loop_closed: bool = False,
    ) -> DiscoveryLoopMetrics:
        return DiscoveryLoopMetrics(
            stage_count=len(loop.stages),
            validated_stage_count=sum(item.validated for item in loop.stages),
            evidence_stage_count=sum(
                item.evidence_bearing
                for item in loop.stages
            ),
            decision_count=len(loop.decisions),
            cycle_index=loop.cycle_index,
            loop_closed=loop_closed,
        )

    @staticmethod
    def _derive_next_memory_sha256(loop: DiscoveryLoopRecord) -> str:
        payload = {
            "loop_id": loop.loop_id,
            "cycle_index": loop.cycle_index,
            "scientific_memory_sha256": loop.scientific_memory_sha256,
            "stages": [
                {
                    "stage": item.stage.value,
                    "artifact_id": item.artifact_id,
                    "artifact_sha256": item.artifact_sha256,
                    "validated": item.validated,
                    "evidence_bearing": item.evidence_bearing,
                }
                for item in loop.stages
            ],
            "decisions": [
                item.decision_sha256
                for item in loop.decisions
            ],
        }

        return sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

    def _append_event(
        self,
        loop: DiscoveryLoopRecord,
        *,
        kind: DiscoveryLoopEventKind,
        subject_id: str,
        detail: str,
    ) -> DiscoveryLoopRecord:
        parent = (
            loop.events[-1].event_sha256
            if loop.events
            else None
        )

        event = DiscoveryLoopEvent.build(
            sequence=len(loop.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            replace(
                loop,
                events=(*loop.events, event),
            )
        )

    @staticmethod
    def _seal(loop: DiscoveryLoopRecord) -> DiscoveryLoopRecord:
        payload = {
            "loop_id": loop.loop_id,
            "scientific_memory_sha256": loop.scientific_memory_sha256,
            "state": loop.state.value,
            "cycle_index": loop.cycle_index,
            "stages": [
                {
                    "stage": item.stage.value,
                    "artifact_id": item.artifact_id,
                    "artifact_sha256": item.artifact_sha256,
                    "validated": item.validated,
                    "evidence_bearing": item.evidence_bearing,
                    "metadata": list(item.metadata),
                }
                for item in loop.stages
            ],
            "decisions": [
                item.decision_sha256
                for item in loop.decisions
            ],
            "events": [
                item.event_sha256
                for item in loop.events
            ],
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return replace(loop, loop_sha256=digest)
