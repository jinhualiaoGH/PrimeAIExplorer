from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .federated_strategy_contracts import (
    FederatedAdaptationKind,
    FederatedAdaptationProposal,
    FederatedObjectiveAdaptationResult,
    FederatedObjectiveState,
    FederatedStrategicObjective,
    FederatedStrategyEvent,
    FederatedStrategyEventKind,
    FederatedStrategyMetrics,
    FederatedStrategyPolicy,
    FederatedStrategyRecord,
    FederatedStrategyState,
)


class FederatedStrategyEngine:
    """
    Govern long-horizon strategy across a scientific federation.

    N17 consumes institution-level support signals and federation state.
    It does not establish scientific truth and does not execute lower-level science.
    """

    def register(
        self,
        *,
        strategy_id: str,
        federation_sha256: str,
        objectives: tuple[FederatedStrategicObjective, ...],
        reason: str = "federated scientific strategy registered",
    ) -> FederatedStrategyRecord:
        if not strategy_id or not strategy_id.strip():
            raise ValueError("strategy_id must be non-empty.")

        if not federation_sha256 or not federation_sha256.strip():
            raise ValueError("federation_sha256 must be non-empty.")

        if not objectives:
            raise ValueError(
                "federated strategy must contain at least one objective."
            )

        ordered = tuple(
            sorted(
                objectives,
                key=lambda objective: objective.objective_id,
            )
        )

        ids = [
            objective.objective_id
            for objective in ordered
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "duplicate objective_id in federated strategy."
            )

        strategy = FederatedStrategyRecord(
            strategy_id=strategy_id,
            federation_sha256=federation_sha256,
            state=FederatedStrategyState.DRAFT,
            objectives=ordered,
        )

        return self._append_event(
            strategy,
            kind=FederatedStrategyEventKind.REGISTERED,
            subject_id=strategy_id,
            detail=reason,
        )

    def activate(
        self,
        *,
        strategy: FederatedStrategyRecord,
        reason: str = "federated strategy activated",
    ) -> FederatedStrategyRecord:
        if strategy.state is not FederatedStrategyState.DRAFT:
            raise ValueError("only draft federated strategy can activate.")

        return self._append_event(
            replace(
                strategy,
                state=FederatedStrategyState.ACTIVE,
            ),
            kind=FederatedStrategyEventKind.ACTIVATED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def pause(
        self,
        *,
        strategy: FederatedStrategyRecord,
        policy: FederatedStrategyPolicy | None = None,
        reason: str = "federated strategy paused",
    ) -> FederatedStrategyRecord:
        policy = policy or FederatedStrategyPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if strategy.state is not FederatedStrategyState.ACTIVE:
            raise ValueError("only active federated strategy can pause.")

        return self._append_event(
            replace(
                strategy,
                state=FederatedStrategyState.PAUSED,
            ),
            kind=FederatedStrategyEventKind.PAUSED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        strategy: FederatedStrategyRecord,
        policy: FederatedStrategyPolicy | None = None,
        reason: str = "federated strategy resumed",
    ) -> FederatedStrategyRecord:
        policy = policy or FederatedStrategyPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if strategy.state is not FederatedStrategyState.PAUSED:
            raise ValueError("only paused federated strategy can resume.")

        return self._append_event(
            replace(
                strategy,
                state=FederatedStrategyState.ACTIVE,
            ),
            kind=FederatedStrategyEventKind.RESUMED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    @staticmethod
    def calculate_objective_score(
        *,
        evidence_support: float,
        federation_alignment: float,
        cross_institution_diversity: float,
        resilience_value: float,
        coordination_value: float,
        estimated_allocation: float,
        policy: FederatedStrategyPolicy | None = None,
    ) -> float:
        policy = policy or FederatedStrategyPolicy()

        return (
            policy.evidence_weight * float(evidence_support)
            + policy.federation_alignment_weight * float(federation_alignment)
            + policy.cross_institution_diversity_weight
            * float(cross_institution_diversity)
            + policy.resilience_weight * float(resilience_value)
            + policy.coordination_weight * float(coordination_value)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_objectives(
        self,
        *,
        strategy: FederatedStrategyRecord,
        policy: FederatedStrategyPolicy | None = None,
        reason: str = "federated strategic objectives adapted",
    ) -> FederatedObjectiveAdaptationResult:
        policy = policy or FederatedStrategyPolicy()

        if strategy.state not in {
            FederatedStrategyState.DRAFT,
            FederatedStrategyState.ACTIVE,
            FederatedStrategyState.ADAPTING,
            FederatedStrategyState.PAUSED,
        }:
            raise ValueError(
                "federated strategy state does not allow objective adaptation."
            )

        scored: list[FederatedStrategicObjective] = []

        for objective in strategy.objectives:
            if objective.state in {
                FederatedObjectiveState.RETIRED,
                FederatedObjectiveState.COMPLETED,
            }:
                scored.append(objective)
                continue

            score = self.calculate_objective_score(
                evidence_support=objective.evidence_support,
                federation_alignment=objective.federation_alignment,
                cross_institution_diversity=(
                    objective.cross_institution_diversity
                ),
                resilience_value=objective.resilience_value,
                coordination_value=objective.coordination_value,
                estimated_allocation=objective.estimated_allocation,
                policy=policy,
            )

            scored.append(
                replace(
                    objective,
                    objective_score=score,
                )
            )

        eligible = [
            objective
            for objective in scored
            if objective.state
            not in {
                FederatedObjectiveState.RETIRED,
                FederatedObjectiveState.COMPLETED,
            }
        ]

        ranked = sorted(
            eligible,
            key=lambda objective: (
                -float(objective.objective_score),
                objective.objective_id,
            ),
        )

        selected: list[str] = []
        allocation = 0.0

        for objective in ranked:
            if (
                policy.maximum_active_objectives is not None
                and len(selected) >= policy.maximum_active_objectives
            ):
                break

            candidate_allocation = (
                allocation + objective.estimated_allocation
            )

            if (
                policy.maximum_total_allocation is not None
                and candidate_allocation > policy.maximum_total_allocation
            ):
                continue

            selected.append(objective.objective_id)
            allocation = candidate_allocation

        if len(selected) < policy.minimum_active_objectives:
            raise ValueError(
                "federated objective adaptation cannot satisfy "
                "minimum_active_objectives."
            )

        selected_set = set(selected)
        deferred: list[str] = []
        updated: list[FederatedStrategicObjective] = []

        for objective in scored:
            if objective.state in {
                FederatedObjectiveState.RETIRED,
                FederatedObjectiveState.COMPLETED,
            }:
                updated.append(objective)
                continue

            if objective.objective_id in selected_set:
                updated.append(
                    replace(
                        objective,
                        state=FederatedObjectiveState.ACTIVE,
                    )
                )
            else:
                updated.append(
                    replace(
                        objective,
                        state=FederatedObjectiveState.DEFERRED,
                    )
                )
                deferred.append(objective.objective_id)

        updated_strategy = replace(
            strategy,
            objectives=tuple(
                sorted(
                    updated,
                    key=lambda objective: objective.objective_id,
                )
            ),
        )

        updated_strategy = self._append_event(
            updated_strategy,
            kind=FederatedStrategyEventKind.OBJECTIVES_ADAPTED,
            subject_id=strategy.strategy_id,
            detail=(
                f"{reason}; active={','.join(sorted(selected))}; "
                f"allocation={allocation!r}"
            ),
        )

        return FederatedObjectiveAdaptationResult(
            strategy=updated_strategy,
            active_objective_ids=tuple(sorted(selected)),
            deferred_objective_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_strategy),
        )

    def propose_adaptation(
        self,
        *,
        strategy: FederatedStrategyRecord,
        proposal_id: str,
        kind: FederatedAdaptationKind,
        rationale: str,
        supporting_institution_ids: tuple[str, ...],
        target_objective_ids: tuple[str, ...] = (),
        proposed_allocation_delta: float = 0.0,
        policy: FederatedStrategyPolicy | None = None,
    ) -> FederatedStrategyRecord:
        policy = policy or FederatedStrategyPolicy()

        if strategy.state not in {
            FederatedStrategyState.ACTIVE,
            FederatedStrategyState.ADAPTING,
            FederatedStrategyState.PAUSED,
        }:
            raise ValueError(
                "federated strategy state does not allow adaptation proposals."
            )

        if proposal_id in strategy.proposal_map():
            raise ValueError("duplicate proposal_id.")

        if kind is not FederatedAdaptationKind.CONTINUE:
            if (
                len(supporting_institution_ids)
                < policy.minimum_supporting_institutions_for_change
            ):
                raise ValueError(
                    "federated strategic change lacks minimum "
                    "supporting institutions."
                )

        unknown = (
            set(target_objective_ids)
            - set(strategy.objective_map())
        )

        if unknown:
            raise ValueError(
                "unknown target objective(s): "
                + ", ".join(sorted(unknown))
            )

        proposal = FederatedAdaptationProposal.build(
            proposal_id=proposal_id,
            kind=kind,
            rationale=rationale,
            supporting_institution_ids=tuple(
                sorted(supporting_institution_ids)
            ),
            target_objective_ids=tuple(
                sorted(target_objective_ids)
            ),
            proposed_allocation_delta=proposed_allocation_delta,
        )

        candidate = replace(
            strategy,
            state=FederatedStrategyState.ADAPTING,
            proposals=tuple(
                sorted(
                    (*strategy.proposals, proposal),
                    key=lambda item: item.proposal_id,
                )
            ),
        )

        return self._append_event(
            candidate,
            kind=FederatedStrategyEventKind.ADAPTATION_PROPOSED,
            subject_id=proposal_id,
            detail=(
                f"{kind.value}: {rationale}; "
                f"support={','.join(proposal.supporting_institution_ids)}"
            ),
        )

    def apply_adaptation(
        self,
        *,
        strategy: FederatedStrategyRecord,
        proposal_id: str,
        reason: str = "federated strategic adaptation applied",
    ) -> FederatedStrategyRecord:
        try:
            proposal = strategy.proposal_map()[proposal_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown proposal: {proposal_id}"
            ) from exc

        if strategy.state is not FederatedStrategyState.ADAPTING:
            raise ValueError(
                "only adapting federated strategy can apply an adaptation."
            )

        if proposal.kind is FederatedAdaptationKind.PAUSE:
            state = FederatedStrategyState.PAUSED
        elif proposal.kind is FederatedAdaptationKind.RETIRE:
            state = FederatedStrategyState.RETIRED
        else:
            state = FederatedStrategyState.ACTIVE

        return self._append_event(
            replace(
                strategy,
                state=state,
            ),
            kind=FederatedStrategyEventKind.ADAPTATION_APPLIED,
            subject_id=proposal_id,
            detail=f"{proposal.kind.value}: {reason}",
        )

    def change_objective_state(
        self,
        *,
        strategy: FederatedStrategyRecord,
        objective_id: str,
        to_state: FederatedObjectiveState,
        reason: str,
        policy: FederatedStrategyPolicy | None = None,
    ) -> FederatedStrategyRecord:
        policy = policy or FederatedStrategyPolicy()

        objective = self._require_objective(
            strategy,
            objective_id,
        )

        if (
            objective.state is FederatedObjectiveState.RETIRED
            and to_state is not FederatedObjectiveState.RETIRED
        ):
            raise ValueError("retired federated objective is terminal.")

        if (
            objective.state is FederatedObjectiveState.COMPLETED
            and to_state is not FederatedObjectiveState.COMPLETED
        ):
            raise ValueError("completed federated objective is terminal.")

        updated = replace(
            objective,
            state=to_state,
        )

        candidate = replace(
            strategy,
            objectives=self._replace_objective(
                strategy.objectives,
                updated,
            ),
        )

        active_count = sum(
            item.state is FederatedObjectiveState.ACTIVE
            for item in candidate.objectives
        )

        if (
            strategy.state is FederatedStrategyState.ACTIVE
            and active_count < policy.minimum_active_objectives
        ):
            raise ValueError(
                "operation would violate minimum_active_objectives."
            )

        return self._append_event(
            candidate,
            kind=FederatedStrategyEventKind.OBJECTIVES_ADAPTED,
            subject_id=objective_id,
            detail=(
                f"{objective.state.value}->{to_state.value}: {reason}"
            ),
        )

    def supersede(
        self,
        *,
        strategy: FederatedStrategyRecord,
        reason: str,
    ) -> FederatedStrategyRecord:
        if strategy.state in {
            FederatedStrategyState.SUPERSEDED,
            FederatedStrategyState.RETIRED,
        }:
            raise ValueError(
                "superseded/retired federated strategy cannot be superseded."
            )

        return self._append_event(
            replace(
                strategy,
                state=FederatedStrategyState.SUPERSEDED,
            ),
            kind=FederatedStrategyEventKind.SUPERSEDED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def retire(
        self,
        *,
        strategy: FederatedStrategyRecord,
        reason: str,
    ) -> FederatedStrategyRecord:
        if strategy.state is FederatedStrategyState.RETIRED:
            raise ValueError("federated strategy is already retired.")

        return self._append_event(
            replace(
                strategy,
                state=FederatedStrategyState.RETIRED,
            ),
            kind=FederatedStrategyEventKind.RETIRED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def metrics(
        self,
        strategy: FederatedStrategyRecord,
    ) -> FederatedStrategyMetrics:
        active = [
            objective
            for objective in strategy.objectives
            if objective.state is FederatedObjectiveState.ACTIVE
        ]

        scores = [
            float(objective.objective_score)
            for objective in active
            if objective.objective_score is not None
        ]

        domains = {
            domain
            for objective in active
            for domain in objective.preferred_domains
        }

        return FederatedStrategyMetrics(
            objective_count=len(strategy.objectives),
            active_count=len(active),
            deferred_count=sum(
                objective.state is FederatedObjectiveState.DEFERRED
                for objective in strategy.objectives
            ),
            completed_count=sum(
                objective.state is FederatedObjectiveState.COMPLETED
                for objective in strategy.objectives
            ),
            retired_count=sum(
                objective.state is FederatedObjectiveState.RETIRED
                for objective in strategy.objectives
            ),
            active_total_allocation=sum(
                objective.estimated_allocation
                for objective in active
            ),
            active_domain_count=len(domains),
            mean_active_objective_score=(
                mean(scores)
                if scores
                else None
            ),
            proposal_count=len(strategy.proposals),
        )

    @staticmethod
    def _require_objective(
        strategy: FederatedStrategyRecord,
        objective_id: str,
    ) -> FederatedStrategicObjective:
        try:
            return strategy.objective_map()[objective_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown objective: {objective_id}"
            ) from exc

    @staticmethod
    def _replace_objective(
        objectives: tuple[FederatedStrategicObjective, ...],
        updated: FederatedStrategicObjective,
    ) -> tuple[FederatedStrategicObjective, ...]:
        return tuple(
            sorted(
                (
                    updated
                    if objective.objective_id == updated.objective_id
                    else objective
                    for objective in objectives
                ),
                key=lambda objective: objective.objective_id,
            )
        )

    def _append_event(
        self,
        strategy: FederatedStrategyRecord,
        *,
        kind: FederatedStrategyEventKind,
        subject_id: str,
        detail: str,
    ) -> FederatedStrategyRecord:
        parent = (
            strategy.events[-1].event_sha256
            if strategy.events
            else None
        )

        event = FederatedStrategyEvent.build(
            sequence=len(strategy.events) + 1,
            kind=kind,
            subject_id=subject_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            replace(
                strategy,
                events=(*strategy.events, event),
            )
        )

    @staticmethod
    def _seal(
        strategy: FederatedStrategyRecord,
    ) -> FederatedStrategyRecord:
        payload = {
            "strategy_id": strategy.strategy_id,
            "federation_sha256": strategy.federation_sha256,
            "state": strategy.state.value,
            "objectives": [
                {
                    "objective_id": objective.objective_id,
                    "description": objective.description,
                    "state": objective.state.value,
                    "evidence_support": objective.evidence_support,
                    "federation_alignment": objective.federation_alignment,
                    "cross_institution_diversity": (
                        objective.cross_institution_diversity
                    ),
                    "resilience_value": objective.resilience_value,
                    "coordination_value": objective.coordination_value,
                    "estimated_allocation": objective.estimated_allocation,
                    "objective_score": objective.objective_score,
                    "supporting_institution_ids": list(
                        objective.supporting_institution_ids
                    ),
                    "preferred_domains": list(objective.preferred_domains),
                    "avoid_domains": list(objective.avoid_domains),
                    "metadata": list(objective.metadata),
                }
                for objective in strategy.objectives
            ],
            "proposals": [
                proposal.proposal_sha256
                for proposal in strategy.proposals
            ],
            "events": [
                event.event_sha256
                for event in strategy.events
            ],
        }

        digest = sha256(
            json.dumps(
                payload,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest()

        return replace(
            strategy,
            strategy_sha256=digest,
        )
