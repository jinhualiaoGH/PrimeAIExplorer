from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
from statistics import mean

from .experiment_strategy_contracts import (
    ExperimentProposal,
    ExperimentProposalState,
    ExperimentSelectionResult,
    ExperimentStrategyEvent,
    ExperimentStrategyEventKind,
    ExperimentStrategyMetrics,
    ExperimentStrategyPolicy,
    ExperimentStrategySnapshot,
)


_TERMINAL_STATES = {
    ExperimentProposalState.REJECTED,
}


class ExperimentStrategyEngine:
    """
    Plan and rank discriminative scientific experiments without executing them.

    N8 is intentionally execution-neutral: SELECTED means selected for a plan,
    not running, completed, successful, or scientifically confirmed.
    """

    def empty(self) -> ExperimentStrategySnapshot:
        return self._seal(ExperimentStrategySnapshot())

    def register(
        self,
        *,
        strategy: ExperimentStrategySnapshot,
        experiment_id: str,
        objective: str,
        theory_ids: tuple[str, ...],
        metadata: dict[str, str] | None = None,
        reason: str = "registered experiment proposal",
    ) -> ExperimentStrategySnapshot:
        proposals = strategy.proposal_map()

        if experiment_id in proposals:
            raise ValueError(
                f"experiment already registered: {experiment_id}"
            )

        proposal = ExperimentProposal(
            experiment_id=experiment_id,
            objective=objective,
            theory_ids=tuple(sorted(theory_ids)),
            metadata=tuple(sorted((metadata or {}).items())),
        )

        updated = tuple(
            sorted(
                (*strategy.proposals, proposal),
                key=lambda item: item.experiment_id,
            )
        )

        return self._append_event(
            ExperimentStrategySnapshot(
                proposals=updated,
                events=strategy.events,
            ),
            kind=ExperimentStrategyEventKind.REGISTERED,
            experiment_id=experiment_id,
            detail=reason,
        )

    def assess(
        self,
        *,
        strategy: ExperimentStrategySnapshot,
        experiment_id: str,
        expected_information_gain: float,
        discrimination_score: float,
        estimated_cost: float,
        policy: ExperimentStrategyPolicy | None = None,
        reason: str = "experiment proposal assessed",
    ) -> ExperimentStrategySnapshot:
        policy = policy or ExperimentStrategyPolicy()
        proposal = self._require_proposal(
            strategy,
            experiment_id,
        )

        if proposal.state in _TERMINAL_STATES:
            raise ValueError(
                "rejected experiment proposals cannot be reassessed."
            )

        for name, value in (
            ("expected_information_gain", expected_information_gain),
            ("discrimination_score", discrimination_score),
            ("estimated_cost", estimated_cost),
        ):
            if not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be numeric.")
            if value < 0:
                raise ValueError(f"{name} must be >= 0.")

        utility = self.calculate_utility(
            expected_information_gain=float(
                expected_information_gain
            ),
            discrimination_score=float(discrimination_score),
            estimated_cost=float(estimated_cost),
            policy=policy,
        )

        updated_proposal = replace(
            proposal,
            state=ExperimentProposalState.ELIGIBLE,
            expected_information_gain=float(
                expected_information_gain
            ),
            discrimination_score=float(discrimination_score),
            estimated_cost=float(estimated_cost),
            utility_score=utility,
        )

        updated = self._replace_proposal(
            strategy.proposals,
            updated_proposal,
        )

        return self._append_event(
            ExperimentStrategySnapshot(
                proposals=updated,
                events=strategy.events,
            ),
            kind=ExperimentStrategyEventKind.ASSESSED,
            experiment_id=experiment_id,
            detail=(
                f"{reason}; eig={float(expected_information_gain)!r}; "
                f"discrimination={float(discrimination_score)!r}; "
                f"cost={float(estimated_cost)!r}; utility={utility!r}"
            ),
        )

    @staticmethod
    def calculate_utility(
        *,
        expected_information_gain: float,
        discrimination_score: float,
        estimated_cost: float,
        policy: ExperimentStrategyPolicy | None = None,
    ) -> float:
        policy = policy or ExperimentStrategyPolicy()

        return (
            policy.information_weight
            * float(expected_information_gain)
            + policy.discrimination_weight
            * float(discrimination_score)
            - policy.cost_weight
            * float(estimated_cost)
        )

    def change_state(
        self,
        *,
        strategy: ExperimentStrategySnapshot,
        experiment_id: str,
        to_state: ExperimentProposalState,
        reason: str,
    ) -> ExperimentStrategySnapshot:
        proposal = self._require_proposal(
            strategy,
            experiment_id,
        )

        if proposal.state in _TERMINAL_STATES:
            if to_state is not proposal.state:
                raise ValueError(
                    "rejected experiment proposal is terminal."
                )

        if to_state is ExperimentProposalState.SELECTED:
            if proposal.utility_score is None:
                raise ValueError(
                    "unassessed experiment cannot be selected."
                )

        updated_proposal = replace(
            proposal,
            state=to_state,
        )
        updated = self._replace_proposal(
            strategy.proposals,
            updated_proposal,
        )

        return self._append_event(
            ExperimentStrategySnapshot(
                proposals=updated,
                events=strategy.events,
            ),
            kind=ExperimentStrategyEventKind.STATE_CHANGED,
            experiment_id=experiment_id,
            detail=(
                f"{proposal.state.value}->{to_state.value}: {reason}"
            ),
        )

    def select(
        self,
        *,
        strategy: ExperimentStrategySnapshot,
        policy: ExperimentStrategyPolicy | None = None,
        reason: str = "discriminative experiment strategy selected",
    ) -> ExperimentSelectionResult:
        policy = policy or ExperimentStrategyPolicy()

        eligible = [
            proposal
            for proposal in strategy.proposals
            if proposal.state
            in {
                ExperimentProposalState.ELIGIBLE,
                ExperimentProposalState.DEFERRED,
                ExperimentProposalState.SELECTED,
            }
            and proposal.utility_score is not None
            and proposal.estimated_cost is not None
        ]

        ranked = sorted(
            eligible,
            key=lambda proposal: (
                -float(proposal.utility_score),
                proposal.experiment_id,
            ),
        )

        selected_ids: list[str] = []
        total_cost = 0.0

        for proposal in ranked:
            if (
                policy.maximum_selected is not None
                and len(selected_ids) >= policy.maximum_selected
            ):
                break

            candidate_cost = total_cost + float(
                proposal.estimated_cost
            )

            if (
                policy.maximum_total_cost is not None
                and candidate_cost > policy.maximum_total_cost
            ):
                continue

            selected_ids.append(proposal.experiment_id)
            total_cost = candidate_cost

        if len(selected_ids) < policy.minimum_selected:
            raise ValueError(
                "selection cannot satisfy policy.minimum_selected "
                "under the current constraints."
            )

        selected_set = set(selected_ids)
        deferred_ids: list[str] = []
        updated_proposals: list[ExperimentProposal] = []

        for proposal in strategy.proposals:
            updated = proposal

            if proposal in eligible:
                if proposal.experiment_id in selected_set:
                    updated = replace(
                        proposal,
                        state=ExperimentProposalState.SELECTED,
                    )
                else:
                    updated = replace(
                        proposal,
                        state=ExperimentProposalState.DEFERRED,
                    )
                    deferred_ids.append(
                        proposal.experiment_id
                    )

            updated_proposals.append(updated)

        selected_strategy = ExperimentStrategySnapshot(
            proposals=tuple(
                sorted(
                    updated_proposals,
                    key=lambda item: item.experiment_id,
                )
            ),
            events=strategy.events,
        )

        selected_strategy = self._append_event(
            selected_strategy,
            kind=ExperimentStrategyEventKind.SELECTION_APPLIED,
            experiment_id=None,
            detail=(
                f"{reason}; selected="
                f"{','.join(sorted(selected_ids))}; "
                f"selected_cost={total_cost!r}"
            ),
        )

        metrics = self.metrics(selected_strategy)

        return ExperimentSelectionResult(
            strategy=selected_strategy,
            selected_experiment_ids=tuple(
                sorted(selected_ids)
            ),
            deferred_experiment_ids=tuple(
                sorted(deferred_ids)
            ),
            metrics=metrics,
        )

    def metrics(
        self,
        strategy: ExperimentStrategySnapshot,
    ) -> ExperimentStrategyMetrics:
        selected = [
            proposal
            for proposal in strategy.proposals
            if proposal.state is ExperimentProposalState.SELECTED
        ]

        selected_utilities = [
            float(proposal.utility_score)
            for proposal in selected
            if proposal.utility_score is not None
        ]

        covered_theories = {
            theory_id
            for proposal in selected
            for theory_id in proposal.theory_ids
        }

        return ExperimentStrategyMetrics(
            proposal_count=len(strategy.proposals),
            proposed_count=sum(
                proposal.state is ExperimentProposalState.PROPOSED
                for proposal in strategy.proposals
            ),
            eligible_count=sum(
                proposal.state is ExperimentProposalState.ELIGIBLE
                for proposal in strategy.proposals
            ),
            selected_count=len(selected),
            deferred_count=sum(
                proposal.state is ExperimentProposalState.DEFERRED
                for proposal in strategy.proposals
            ),
            rejected_count=sum(
                proposal.state is ExperimentProposalState.REJECTED
                for proposal in strategy.proposals
            ),
            assessed_count=sum(
                proposal.utility_score is not None
                for proposal in strategy.proposals
            ),
            selected_total_cost=sum(
                float(proposal.estimated_cost)
                for proposal in selected
                if proposal.estimated_cost is not None
            ),
            selected_mean_utility=(
                mean(selected_utilities)
                if selected_utilities
                else None
            ),
            theory_coverage_count=len(covered_theories),
        )

    def _require_proposal(
        self,
        strategy: ExperimentStrategySnapshot,
        experiment_id: str,
    ) -> ExperimentProposal:
        try:
            return strategy.proposal_map()[experiment_id]
        except KeyError as exc:
            raise KeyError(
                f"unknown experiment: {experiment_id}"
            ) from exc

    @staticmethod
    def _replace_proposal(
        proposals: tuple[ExperimentProposal, ...],
        updated: ExperimentProposal,
    ) -> tuple[ExperimentProposal, ...]:
        replaced = tuple(
            updated
            if proposal.experiment_id == updated.experiment_id
            else proposal
            for proposal in proposals
        )

        return tuple(
            sorted(
                replaced,
                key=lambda item: item.experiment_id,
            )
        )

    def _append_event(
        self,
        strategy: ExperimentStrategySnapshot,
        *,
        kind: ExperimentStrategyEventKind,
        experiment_id: str | None,
        detail: str,
    ) -> ExperimentStrategySnapshot:
        parent = (
            strategy.events[-1].event_sha256
            if strategy.events
            else None
        )

        event = ExperimentStrategyEvent.build(
            sequence=len(strategy.events) + 1,
            kind=kind,
            experiment_id=experiment_id,
            detail=detail,
            parent_event_sha256=parent,
        )

        return self._seal(
            ExperimentStrategySnapshot(
                proposals=strategy.proposals,
                events=(*strategy.events, event),
            )
        )

    @staticmethod
    def _seal(
        strategy: ExperimentStrategySnapshot,
    ) -> ExperimentStrategySnapshot:
        payload = {
            "proposals": [
                {
                    "experiment_id": proposal.experiment_id,
                    "objective": proposal.objective,
                    "theory_ids": list(proposal.theory_ids),
                    "state": proposal.state.value,
                    "expected_information_gain":
                        proposal.expected_information_gain,
                    "discrimination_score":
                        proposal.discrimination_score,
                    "estimated_cost":
                        proposal.estimated_cost,
                    "utility_score":
                        proposal.utility_score,
                    "metadata": list(proposal.metadata),
                }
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
