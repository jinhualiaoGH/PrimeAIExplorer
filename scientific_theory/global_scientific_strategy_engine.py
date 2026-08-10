from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .global_scientific_strategy_contracts import (
    EcosystemAdaptationKind,
    EcosystemAdaptationProposal,
    EcosystemObjectiveAdaptationResult,
    EcosystemObjectiveState,
    EcosystemStrategicObjective,
    GlobalScientificStrategyRecord,
    GlobalStrategyEvent,
    GlobalStrategyEventKind,
    GlobalStrategyMetrics,
    GlobalStrategyPolicy,
    GlobalStrategyState,
)


class GlobalScientificStrategyEngine:
    """
    Govern long-horizon strategy for the global research ecosystem.

    N19 consumes federation-level portfolio signals from N18.
    It does not establish scientific truth or execute lower-level science.
    """

    def register(
        self,
        *,
        strategy_id: str,
        global_portfolio_sha256: str,
        objectives: tuple[EcosystemStrategicObjective, ...],
        reason: str = "global scientific strategy registered",
    ) -> GlobalScientificStrategyRecord:
        if not strategy_id or not strategy_id.strip():
            raise ValueError("strategy_id must be non-empty.")

        if not global_portfolio_sha256 or not global_portfolio_sha256.strip():
            raise ValueError("global_portfolio_sha256 must be non-empty.")

        if not objectives:
            raise ValueError(
                "global scientific strategy must contain at least one objective."
            )

        ordered = tuple(
            sorted(
                objectives,
                key=lambda objective: objective.objective_id,
            )
        )

        ids = [objective.objective_id for objective in ordered]

        if len(ids) != len(set(ids)):
            raise ValueError(
                "duplicate objective_id in global scientific strategy."
            )

        strategy = GlobalScientificStrategyRecord(
            strategy_id=strategy_id,
            global_portfolio_sha256=global_portfolio_sha256,
            state=GlobalStrategyState.DRAFT,
            objectives=ordered,
        )

        return self._append_event(
            strategy,
            kind=GlobalStrategyEventKind.REGISTERED,
            subject_id=strategy_id,
            detail=reason,
        )

    def activate(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        reason: str = "global scientific strategy activated",
    ) -> GlobalScientificStrategyRecord:
        if strategy.state is not GlobalStrategyState.DRAFT:
            raise ValueError("only draft global strategy can activate.")

        return self._append_event(
            replace(strategy, state=GlobalStrategyState.ACTIVE),
            kind=GlobalStrategyEventKind.ACTIVATED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def pause(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        policy: GlobalStrategyPolicy | None = None,
        reason: str = "global scientific strategy paused",
    ) -> GlobalScientificStrategyRecord:
        policy = policy or GlobalStrategyPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if strategy.state is not GlobalStrategyState.ACTIVE:
            raise ValueError("only active global strategy can pause.")

        return self._append_event(
            replace(strategy, state=GlobalStrategyState.PAUSED),
            kind=GlobalStrategyEventKind.PAUSED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def resume(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        policy: GlobalStrategyPolicy | None = None,
        reason: str = "global scientific strategy resumed",
    ) -> GlobalScientificStrategyRecord:
        policy = policy or GlobalStrategyPolicy()

        if not policy.allow_pause_resume:
            raise ValueError("policy does not allow pause/resume.")

        if strategy.state is not GlobalStrategyState.PAUSED:
            raise ValueError("only paused global strategy can resume.")

        return self._append_event(
            replace(strategy, state=GlobalStrategyState.ACTIVE),
            kind=GlobalStrategyEventKind.RESUMED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    @staticmethod
    def calculate_objective_score(
        *,
        evidence_support: float,
        global_alignment: float,
        ecosystem_diversity: float,
        resilience_value: float,
        coordination_value: float,
        learning_value: float,
        estimated_allocation: float,
        policy: GlobalStrategyPolicy | None = None,
    ) -> float:
        policy = policy or GlobalStrategyPolicy()

        return (
            policy.evidence_weight * float(evidence_support)
            + policy.global_alignment_weight * float(global_alignment)
            + policy.ecosystem_diversity_weight * float(ecosystem_diversity)
            + policy.resilience_weight * float(resilience_value)
            + policy.coordination_weight * float(coordination_value)
            + policy.learning_value_weight * float(learning_value)
            - policy.cost_weight * float(estimated_allocation)
        )

    def adapt_objectives(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        policy: GlobalStrategyPolicy | None = None,
        reason: str = "global ecosystem objectives adapted",
    ) -> EcosystemObjectiveAdaptationResult:
        policy = policy or GlobalStrategyPolicy()

        if strategy.state not in {
            GlobalStrategyState.DRAFT,
            GlobalStrategyState.ACTIVE,
            GlobalStrategyState.ADAPTING,
            GlobalStrategyState.PAUSED,
        }:
            raise ValueError(
                "global strategy state does not allow objective adaptation."
            )

        scored: list[EcosystemStrategicObjective] = []

        for objective in strategy.objectives:
            if objective.state in {
                EcosystemObjectiveState.RETIRED,
                EcosystemObjectiveState.COMPLETED,
            }:
                scored.append(objective)
                continue

            score = self.calculate_objective_score(
                evidence_support=objective.evidence_support,
                global_alignment=objective.global_alignment,
                ecosystem_diversity=objective.ecosystem_diversity,
                resilience_value=objective.resilience_value,
                coordination_value=objective.coordination_value,
                learning_value=objective.learning_value,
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
                EcosystemObjectiveState.RETIRED,
                EcosystemObjectiveState.COMPLETED,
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

            candidate = allocation + objective.estimated_allocation

            if (
                policy.maximum_total_allocation is not None
                and candidate > policy.maximum_total_allocation
            ):
                continue

            selected.append(objective.objective_id)
            allocation = candidate

        if len(selected) < policy.minimum_active_objectives:
            raise ValueError(
                "global objective adaptation cannot satisfy "
                "minimum_active_objectives."
            )

        selected_set = set(selected)
        deferred: list[str] = []
        updated: list[EcosystemStrategicObjective] = []

        for objective in scored:
            if objective.state in {
                EcosystemObjectiveState.RETIRED,
                EcosystemObjectiveState.COMPLETED,
            }:
                updated.append(objective)
                continue

            if objective.objective_id in selected_set:
                updated.append(
                    replace(
                        objective,
                        state=EcosystemObjectiveState.ACTIVE,
                    )
                )
            else:
                updated.append(
                    replace(
                        objective,
                        state=EcosystemObjectiveState.DEFERRED,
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
            kind=GlobalStrategyEventKind.OBJECTIVES_ADAPTED,
            subject_id=strategy.strategy_id,
            detail=(
                f"{reason}; active={','.join(sorted(selected))}; "
                f"allocation={allocation!r}"
            ),
        )

        return EcosystemObjectiveAdaptationResult(
            strategy=updated_strategy,
            active_objective_ids=tuple(sorted(selected)),
            deferred_objective_ids=tuple(sorted(deferred)),
            metrics=self.metrics(updated_strategy),
        )

    def propose_adaptation(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        proposal_id: str,
        kind: EcosystemAdaptationKind,
        rationale: str,
        supporting_federation_ids: tuple[str, ...],
        target_objective_ids: tuple[str, ...] = (),
        proposed_allocation_delta: float = 0.0,
        policy: GlobalStrategyPolicy | None = None,
    ) -> GlobalScientificStrategyRecord:
        policy = policy or GlobalStrategyPolicy()

        if strategy.state not in {
            GlobalStrategyState.ACTIVE,
            GlobalStrategyState.ADAPTING,
            GlobalStrategyState.PAUSED,
        }:
            raise ValueError(
                "global strategy state does not allow adaptation proposals."
            )

        if proposal_id in strategy.proposal_map():
            raise ValueError("duplicate proposal_id.")

        if kind is not EcosystemAdaptationKind.CONTINUE:
            if (
                len(supporting_federation_ids)
                < policy.minimum_supporting_federations_for_change
            ):
                raise ValueError(
                    "global strategic change lacks minimum "
                    "supporting federations."
                )

        unknown = set(target_objective_ids) - set(strategy.objective_map())

        if unknown:
            raise ValueError(
                "unknown target objective(s): "
                + ", ".join(sorted(unknown))
            )

        proposal = EcosystemAdaptationProposal.build(
            proposal_id=proposal_id,
            kind=kind,
            rationale=rationale,
            supporting_federation_ids=tuple(sorted(supporting_federation_ids)),
            target_objective_ids=tuple(sorted(target_objective_ids)),
            proposed_allocation_delta=proposed_allocation_delta,
        )

        candidate = replace(
            strategy,
            state=GlobalStrategyState.ADAPTING,
            proposals=tuple(
                sorted(
                    (*strategy.proposals, proposal),
                    key=lambda item: item.proposal_id,
                )
            ),
        )

        return self._append_event(
            candidate,
            kind=GlobalStrategyEventKind.ADAPTATION_PROPOSED,
            subject_id=proposal_id,
            detail=(
                f"{kind.value}: {rationale}; "
                f"support={','.join(proposal.supporting_federation_ids)}"
            ),
        )

    def apply_adaptation(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        proposal_id: str,
        reason: str = "global ecosystem adaptation applied",
    ) -> GlobalScientificStrategyRecord:
        try:
            proposal = strategy.proposal_map()[proposal_id]
        except KeyError as exc:
            raise KeyError(f"unknown proposal: {proposal_id}") from exc

        if strategy.state is not GlobalStrategyState.ADAPTING:
            raise ValueError(
                "only adapting global strategy can apply an adaptation."
            )

        if proposal.kind is EcosystemAdaptationKind.PAUSE:
            state = GlobalStrategyState.PAUSED
        elif proposal.kind is EcosystemAdaptationKind.RETIRE:
            state = GlobalStrategyState.RETIRED
        else:
            state = GlobalStrategyState.ACTIVE

        return self._append_event(
            replace(strategy, state=state),
            kind=GlobalStrategyEventKind.ADAPTATION_APPLIED,
            subject_id=proposal_id,
            detail=f"{proposal.kind.value}: {reason}",
        )

    def change_objective_state(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        objective_id: str,
        to_state: EcosystemObjectiveState,
        reason: str,
        policy: GlobalStrategyPolicy | None = None,
    ) -> GlobalScientificStrategyRecord:
        policy = policy or GlobalStrategyPolicy()

        objective = self._require_objective(strategy, objective_id)

        if (
            objective.state is EcosystemObjectiveState.RETIRED
            and to_state is not EcosystemObjectiveState.RETIRED
        ):
            raise ValueError("retired ecosystem objective is terminal.")

        if (
            objective.state is EcosystemObjectiveState.COMPLETED
            and to_state is not EcosystemObjectiveState.COMPLETED
        ):
            raise ValueError("completed ecosystem objective is terminal.")

        updated = replace(objective, state=to_state)

        candidate = replace(
            strategy,
            objectives=self._replace_objective(
                strategy.objectives,
                updated,
            ),
        )

        active_count = sum(
            item.state is EcosystemObjectiveState.ACTIVE
            for item in candidate.objectives
        )

        if (
            strategy.state is GlobalStrategyState.ACTIVE
            and active_count < policy.minimum_active_objectives
        ):
            raise ValueError(
                "operation would violate minimum_active_objectives."
            )

        return self._append_event(
            candidate,
            kind=GlobalStrategyEventKind.OBJECTIVES_ADAPTED,
            subject_id=objective_id,
            detail=(
                f"{objective.state.value}->{to_state.value}: {reason}"
            ),
        )

    def supersede(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        reason: str,
    ) -> GlobalScientificStrategyRecord:
        if strategy.state in {
            GlobalStrategyState.SUPERSEDED,
            GlobalStrategyState.RETIRED,
        }:
            raise ValueError(
                "superseded/retired global strategy cannot be superseded."
            )

        return self._append_event(
            replace(strategy, state=GlobalStrategyState.SUPERSEDED),
            kind=GlobalStrategyEventKind.SUPERSEDED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def retire(
        self,
        *,
        strategy: GlobalScientificStrategyRecord,
        reason: str,
    ) -> GlobalScientificStrategyRecord:
        if strategy.state is GlobalStrategyState.RETIRED:
            raise ValueError("global strategy is already retired.")

        return self._append_event(
            replace(strategy, state=GlobalStrategyState.RETIRED),
            kind=GlobalStrategyEventKind.RETIRED,
            subject_id=strategy.strategy_id,
            detail=reason,
        )

    def metrics(
        self,
        strategy: GlobalScientificStrategyRecord,
    ) -> GlobalStrategyMetrics:
        active = [
            objective
            for objective in strategy.objectives
            if objective.state is EcosystemObjectiveState.ACTIVE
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

        return GlobalStrategyMetrics(
            objective_count=len(strategy.objectives),
            active_count=len(active),
            deferred_count=sum(
                objective.state is EcosystemObjectiveState.DEFERRED
                for objective in strategy.objectives
            ),
            completed_count=sum(
                objective.state is EcosystemObjectiveState.COMPLETED
                for objective in strategy.objectives
            ),
            retired_count=sum(
                objective.state is EcosystemObjectiveState.RETIRED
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
        strategy: GlobalScientificStrategyRecord,
        objective_id: str,
    ) -> EcosystemStrategicObjective:
        try:
            return strategy.objective_map()[objective_id]
        except KeyError as exc:
            raise KeyError(f"unknown objective: {objective_id}") from exc

    @staticmethod
    def _replace_objective(
        objectives: tuple[EcosystemStrategicObjective, ...],
        updated: EcosystemStrategicObjective,
    ) -> tuple[EcosystemStrategicObjective, ...]:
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
        strategy: GlobalScientificStrategyRecord,
        *,
        kind: GlobalStrategyEventKind,
        subject_id: str,
        detail: str,
    ) -> GlobalScientificStrategyRecord:
        parent = (
            strategy.events[-1].event_sha256
            if strategy.events
            else None
        )

        event = GlobalStrategyEvent.build(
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
        strategy: GlobalScientificStrategyRecord,
    ) -> GlobalScientificStrategyRecord:
        payload = {
            "strategy_id": strategy.strategy_id,
            "global_portfolio_sha256": strategy.global_portfolio_sha256,
            "state": strategy.state.value,
            "objectives": [
                {
                    "objective_id": objective.objective_id,
                    "description": objective.description,
                    "state": objective.state.value,
                    "evidence_support": objective.evidence_support,
                    "global_alignment": objective.global_alignment,
                    "ecosystem_diversity": objective.ecosystem_diversity,
                    "resilience_value": objective.resilience_value,
                    "coordination_value": objective.coordination_value,
                    "learning_value": objective.learning_value,
                    "estimated_allocation": objective.estimated_allocation,
                    "objective_score": objective.objective_score,
                    "supporting_federation_ids": list(
                        objective.supporting_federation_ids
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
