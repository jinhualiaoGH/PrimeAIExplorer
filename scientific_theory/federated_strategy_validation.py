from __future__ import annotations

from .federated_strategy_contracts import (
    FederatedStrategyRecord,
)


def validate_federated_strategy_record(
    strategy: FederatedStrategyRecord,
) -> None:
    objective_ids = [
        objective.objective_id
        for objective in strategy.objectives
    ]

    if len(objective_ids) != len(set(objective_ids)):
        raise ValueError(
            "duplicate objective_id in federated strategy."
        )

    proposal_ids = [
        proposal.proposal_id
        for proposal in strategy.proposals
    ]

    if len(proposal_ids) != len(set(proposal_ids)):
        raise ValueError(
            "duplicate proposal_id in federated strategy."
        )

    known = set(objective_ids)

    for objective in strategy.objectives:
        if set(objective.preferred_domains) & set(objective.avoid_domains):
            raise ValueError(
                "preferred_domains and avoid_domains overlap."
            )

    for proposal in strategy.proposals:
        if not set(proposal.target_objective_ids).issubset(known):
            raise ValueError(
                "proposal references unknown target objective."
            )

    previous = None
    hashes = set()

    for index, event in enumerate(
        strategy.events,
        start=1,
    ):
        if event.sequence != index:
            raise ValueError(
                "federated strategy event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "federated strategy event hash-chain is broken."
            )

        if event.event_sha256 in hashes:
            raise ValueError(
                "duplicate federated strategy event hash."
            )

        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n17_public_api(module: object) -> None:
    required = (
        "FederatedStrategyState",
        "FederatedObjectiveState",
        "FederatedAdaptationKind",
        "FederatedStrategyEventKind",
        "FederatedStrategyPolicy",
        "FederatedStrategicObjective",
        "FederatedAdaptationProposal",
        "FederatedStrategyEvent",
        "FederatedStrategyRecord",
        "FederatedStrategyMetrics",
        "FederatedObjectiveAdaptationResult",
        "FederatedStrategyEngine",
        "validate_federated_strategy_record",
        "validate_n17_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N17 public API missing: "
            + ", ".join(missing)
        )
