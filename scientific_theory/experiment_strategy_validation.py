from __future__ import annotations

from .experiment_strategy_contracts import (
    ExperimentProposalState,
    ExperimentStrategySnapshot,
)


def validate_experiment_strategy_snapshot(
    strategy: ExperimentStrategySnapshot,
) -> None:
    ids = [
        proposal.experiment_id
        for proposal in strategy.proposals
    ]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "duplicate experiment_id in strategy."
        )

    event_hashes = set()
    previous = None

    for index, event in enumerate(
        strategy.events,
        start=1,
    ):
        if event.sequence != index:
            raise ValueError(
                "experiment strategy event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "experiment strategy event hash-chain is broken."
            )

        if event.event_sha256 in event_hashes:
            raise ValueError(
                "duplicate experiment strategy event hash."
            )

        event_hashes.add(event.event_sha256)
        previous = event.event_sha256

    for proposal in strategy.proposals:
        if len(proposal.theory_ids) < 2:
            raise ValueError(
                "discriminative proposal targets fewer than two theories."
            )

        if len(set(proposal.theory_ids)) != len(
            proposal.theory_ids
        ):
            raise ValueError(
                "duplicate theory_id in experiment proposal."
            )

        if proposal.state in {
            ExperimentProposalState.ELIGIBLE,
            ExperimentProposalState.SELECTED,
            ExperimentProposalState.DEFERRED,
        }:
            if (
                proposal.expected_information_gain is None
                or proposal.discrimination_score is None
                or proposal.estimated_cost is None
                or proposal.utility_score is None
            ):
                raise ValueError(
                    "assessed proposal state lacks assessment fields."
                )


def validate_n8_public_api(module: object) -> None:
    required = (
        "ExperimentProposalState",
        "ExperimentStrategyEventKind",
        "ExperimentStrategyPolicy",
        "ExperimentProposal",
        "ExperimentStrategyEvent",
        "ExperimentStrategySnapshot",
        "ExperimentStrategyMetrics",
        "ExperimentSelectionResult",
        "ExperimentStrategyEngine",
        "validate_experiment_strategy_snapshot",
        "validate_n8_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N8 public API missing: "
            + ", ".join(missing)
        )
