from __future__ import annotations
from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean
from .scientific_program_contracts import (
    PriorityAdaptationResult, ResearchPriority, ResearchPriorityState,
    ScientificProgramEvent, ScientificProgramEventKind, ScientificProgramMetrics,
    ScientificProgramPolicy, ScientificProgramRecord, ScientificProgramState,
)

class ScientificProgramEngine:
    """Govern long-horizon scientific priorities using truth-neutral N11 memory signals."""

    def register(self, *, program_id: str, memory_sha256: str, priorities: tuple[ResearchPriority, ...], reason: str = "scientific program registered") -> ScientificProgramRecord:
        if not program_id.strip():
            raise ValueError("program_id must be non-empty.")
        if not memory_sha256.strip():
            raise ValueError("memory_sha256 must be non-empty.")
        if not priorities:
            raise ValueError("scientific program must contain at least one priority.")
        ordered = tuple(sorted(priorities, key=lambda x: x.priority_id))
        ids = [x.priority_id for x in ordered]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate priority_id in scientific program.")
        record = ScientificProgramRecord(program_id, memory_sha256, ScientificProgramState.PLANNED, ordered)
        return self._append_event(record, kind=ScientificProgramEventKind.REGISTERED, subject_id=program_id, detail=reason)

    def start(self, *, program: ScientificProgramRecord, reason: str = "scientific program started") -> ScientificProgramRecord:
        if program.state is not ScientificProgramState.PLANNED:
            raise ValueError("only planned scientific program can start.")
        return self._append_event(replace(program, state=ScientificProgramState.ACTIVE), kind=ScientificProgramEventKind.STARTED, subject_id=program.program_id, detail=reason)

    def pause(self, *, program: ScientificProgramRecord, policy: ScientificProgramPolicy | None = None, reason: str = "scientific program paused") -> ScientificProgramRecord:
        policy = policy or ScientificProgramPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if program.state is not ScientificProgramState.ACTIVE:
            raise ValueError("only active scientific program can pause.")
        return self._append_event(replace(program, state=ScientificProgramState.PAUSED), kind=ScientificProgramEventKind.PAUSED, subject_id=program.program_id, detail=reason)

    def resume(self, *, program: ScientificProgramRecord, policy: ScientificProgramPolicy | None = None, reason: str = "scientific program resumed") -> ScientificProgramRecord:
        policy = policy or ScientificProgramPolicy()
        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")
        if program.state is not ScientificProgramState.PAUSED:
            raise ValueError("only paused scientific program can resume.")
        return self._append_event(replace(program, state=ScientificProgramState.ACTIVE), kind=ScientificProgramEventKind.RESUMED, subject_id=program.program_id, detail=reason)

    @staticmethod
    def calculate_priority_score(*, memory_support: float, novelty_score: float, strategic_value: float, estimated_allocation: float, policy: ScientificProgramPolicy | None = None) -> float:
        policy = policy or ScientificProgramPolicy()
        return (
            policy.memory_weight * float(memory_support)
            + policy.novelty_weight * float(novelty_score)
            + policy.strategic_value_weight * float(strategic_value)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_priorities(self, *, program: ScientificProgramRecord, policy: ScientificProgramPolicy | None = None, reason: str = "research priorities adapted from cross-campaign memory") -> PriorityAdaptationResult:
        policy = policy or ScientificProgramPolicy()
        if program.state not in {ScientificProgramState.PLANNED, ScientificProgramState.ACTIVE, ScientificProgramState.PAUSED}:
            raise ValueError("program state does not allow priority adaptation.")

        scored = []
        for p in program.priorities:
            if p.state is ResearchPriorityState.RETIRED:
                scored.append(p)
                continue
            score = self.calculate_priority_score(
                memory_support=p.memory_support, novelty_score=p.novelty_score,
                strategic_value=p.strategic_value, estimated_allocation=p.estimated_allocation,
                policy=policy,
            )
            scored.append(replace(p, priority_score=score))

        eligible = [p for p in scored if p.state is not ResearchPriorityState.RETIRED]
        ranked = sorted(eligible, key=lambda p: (-float(p.priority_score), p.priority_id))

        selected, allocation = [], 0.0
        for p in ranked:
            if policy.maximum_active_priorities is not None and len(selected) >= policy.maximum_active_priorities:
                break
            candidate = allocation + p.estimated_allocation
            if policy.maximum_total_allocation is not None and candidate > policy.maximum_total_allocation:
                continue
            selected.append(p.priority_id)
            allocation = candidate

        if len(selected) < policy.minimum_active_priorities:
            raise ValueError("priority adaptation cannot satisfy minimum_active_priorities.")

        selected_set = set(selected)
        deferred, updated = [], []
        for p in scored:
            if p.state is ResearchPriorityState.RETIRED:
                updated.append(p)
            elif p.priority_id in selected_set:
                updated.append(replace(p, state=ResearchPriorityState.ACTIVE))
            else:
                updated.append(replace(p, state=ResearchPriorityState.DEFERRED))
                deferred.append(p.priority_id)

        updated_program = replace(program, priorities=tuple(sorted(updated, key=lambda p: p.priority_id)))
        updated_program = self._append_event(
            updated_program, kind=ScientificProgramEventKind.PRIORITY_ADAPTED,
            subject_id=program.program_id,
            detail=f"{reason}; active={','.join(sorted(selected))}; allocation={allocation!r}",
        )
        return PriorityAdaptationResult(
            program=updated_program,
            active_priority_ids=tuple(sorted(selected)),
            deferred_priority_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_program),
        )

    def change_priority_state(self, *, program: ScientificProgramRecord, priority_id: str, to_state: ResearchPriorityState, reason: str, policy: ScientificProgramPolicy | None = None) -> ScientificProgramRecord:
        policy = policy or ScientificProgramPolicy()
        p = self._require_priority(program, priority_id)
        if p.state is ResearchPriorityState.RETIRED and to_state is not ResearchPriorityState.RETIRED:
            raise ValueError("retired research priority is terminal.")
        candidate = replace(program, priorities=self._replace_priority(program.priorities, replace(p, state=to_state)))
        active = sum(x.state is ResearchPriorityState.ACTIVE for x in candidate.priorities)
        if program.state is ScientificProgramState.ACTIVE and active < policy.minimum_active_priorities:
            raise ValueError("operation would violate minimum_active_priorities.")
        return self._append_event(candidate, kind=ScientificProgramEventKind.PRIORITY_STATE_CHANGED, subject_id=priority_id, detail=f"{p.state.value}->{to_state.value}: {reason}")

    def complete(self, *, program: ScientificProgramRecord, reason: str = "long-horizon scientific program completed") -> ScientificProgramRecord:
        if program.state not in {ScientificProgramState.ACTIVE, ScientificProgramState.PAUSED}:
            raise ValueError("only active or paused program can complete.")
        return self._append_event(replace(program, state=ScientificProgramState.COMPLETED), kind=ScientificProgramEventKind.COMPLETED, subject_id=program.program_id, detail=reason)

    def stop(self, *, program: ScientificProgramRecord, reason: str) -> ScientificProgramRecord:
        if program.state not in {ScientificProgramState.ACTIVE, ScientificProgramState.PAUSED}:
            raise ValueError("only active or paused program can stop.")
        return self._append_event(replace(program, state=ScientificProgramState.STOPPED), kind=ScientificProgramEventKind.STOPPED, subject_id=program.program_id, detail=reason)

    def cancel(self, *, program: ScientificProgramRecord, reason: str) -> ScientificProgramRecord:
        if program.state in {ScientificProgramState.COMPLETED, ScientificProgramState.CANCELLED}:
            raise ValueError("completed/cancelled program cannot be cancelled.")
        return self._append_event(replace(program, state=ScientificProgramState.CANCELLED), kind=ScientificProgramEventKind.CANCELLED, subject_id=program.program_id, detail=reason)

    def metrics(self, program: ScientificProgramRecord) -> ScientificProgramMetrics:
        active = [p for p in program.priorities if p.state is ResearchPriorityState.ACTIVE]
        scores = [float(p.priority_score) for p in active if p.priority_score is not None]
        return ScientificProgramMetrics(
            priority_count=len(program.priorities),
            proposed_count=sum(p.state is ResearchPriorityState.PROPOSED for p in program.priorities),
            active_count=len(active),
            deferred_count=sum(p.state is ResearchPriorityState.DEFERRED for p in program.priorities),
            retired_count=sum(p.state is ResearchPriorityState.RETIRED for p in program.priorities),
            total_active_allocation=sum(p.estimated_allocation for p in active),
            mean_active_priority_score=mean(scores) if scores else None,
        )

    def _require_priority(self, program, priority_id):
        try:
            return program.priority_map()[priority_id]
        except KeyError as exc:
            raise KeyError(f"unknown priority: {priority_id}") from exc

    @staticmethod
    def _replace_priority(priorities, updated):
        return tuple(sorted((updated if p.priority_id == updated.priority_id else p for p in priorities), key=lambda p: p.priority_id))

    def _append_event(self, program, *, kind, subject_id, detail):
        parent = program.events[-1].event_sha256 if program.events else None
        event = ScientificProgramEvent.build(
            sequence=len(program.events)+1, kind=kind, subject_id=subject_id,
            detail=detail, parent_event_sha256=parent,
        )
        return self._seal(replace(program, events=(*program.events, event)))

    @staticmethod
    def _seal(program):
        payload = {
            "program_id": program.program_id, "memory_sha256": program.memory_sha256,
            "state": program.state.value,
            "priorities": [{
                "priority_id": p.priority_id, "objective": p.objective, "state": p.state.value,
                "memory_support": p.memory_support, "novelty_score": p.novelty_score,
                "strategic_value": p.strategic_value, "estimated_allocation": p.estimated_allocation,
                "priority_score": p.priority_score, "preferred_tags": list(p.preferred_tags),
                "avoid_tags": list(p.avoid_tags), "preferred_routes": list(p.preferred_routes),
                "metadata": list(p.metadata),
            } for p in program.priorities],
            "events": [e.event_sha256 for e in program.events],
        }
        digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return replace(program, program_sha256=digest)
