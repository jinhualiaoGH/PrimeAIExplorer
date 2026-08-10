from __future__ import annotations

from .theory_population_contracts import (
    TheoryPortfolioSnapshot,
)


def validate_theory_portfolio_snapshot(
    portfolio: TheoryPortfolioSnapshot,
) -> None:
    ids = [member.theory_id for member in portfolio.members]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate theory_id in portfolio.")

    event_hashes = set()
    previous = None

    for index, event in enumerate(portfolio.events, start=1):
        if event.sequence != index:
            raise ValueError("portfolio event sequence is not contiguous.")
        if event.parent_event_sha256 != previous:
            raise ValueError("portfolio event hash-chain is broken.")
        if event.event_sha256 in event_hashes:
            raise ValueError("duplicate portfolio event hash.")
        event_hashes.add(event.event_sha256)
        previous = event.event_sha256

    member_map = portfolio.member_map()

    for member in portfolio.members:
        if member.predecessor_theory_id is not None:
            if member.predecessor_theory_id not in member_map:
                raise ValueError("unknown predecessor_theory_id.")
        if member.successor_theory_id is not None:
            if member.successor_theory_id not in member_map:
                raise ValueError("unknown successor_theory_id.")


def validate_n7_public_api(module: object) -> None:
    required = (
        "TheoryPopulationState",
        "TheoryPortfolioEventKind",
        "TheoryPortfolioPolicy",
        "TheoryPortfolioMember",
        "TheoryPortfolioEvent",
        "TheoryPortfolioSnapshot",
        "TheoryPortfolioMetrics",
        "TheoryPortfolioSelectionResult",
        "TheoryPortfolioEngine",
        "validate_theory_portfolio_snapshot",
        "validate_n7_public_api",
    )

    missing = [name for name in required if not hasattr(module, name)]
    if missing:
        raise AttributeError(
            "N7 public API missing: " + ", ".join(missing)
        )
