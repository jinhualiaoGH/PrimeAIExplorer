from __future__ import annotations

from .global_research_portfolio_contracts import (
    GlobalResearchPortfolioRecord,
)


def validate_global_research_portfolio_record(
    portfolio: GlobalResearchPortfolioRecord,
) -> None:
    ids = [
        federation.federation_id
        for federation in portfolio.federations
    ]

    if len(ids) != len(set(ids)):
        raise ValueError(
            "duplicate federation_id in global research portfolio."
        )

    known = set(ids)

    for federation in portfolio.federations:
        if federation.federation_id in federation.complementary_federation_ids:
            raise ValueError(
                "federation cannot complement itself."
            )

        if federation.federation_id in federation.conflicting_federation_ids:
            raise ValueError(
                "federation cannot conflict with itself."
            )

        if set(federation.complementary_federation_ids) & set(
            federation.conflicting_federation_ids
        ):
            raise ValueError(
                "federation cannot be both complementary and conflicting."
            )

        if not set(
            federation.complementary_federation_ids
        ).issubset(known):
            raise ValueError(
                "unknown complementary federation reference."
            )

        if not set(
            federation.conflicting_federation_ids
        ).issubset(known):
            raise ValueError(
                "unknown conflicting federation reference."
            )

    previous = None
    hashes = set()

    for index, event in enumerate(
        portfolio.events,
        start=1,
    ):
        if event.sequence != index:
            raise ValueError(
                "global portfolio event sequence is not contiguous."
            )

        if event.parent_event_sha256 != previous:
            raise ValueError(
                "global portfolio event hash-chain is broken."
            )

        if event.event_sha256 in hashes:
            raise ValueError(
                "duplicate global portfolio event hash."
            )

        hashes.add(event.event_sha256)
        previous = event.event_sha256


def validate_n18_public_api(module: object) -> None:
    required = (
        "GlobalPortfolioState",
        "FederationPortfolioState",
        "GlobalPortfolioEventKind",
        "GlobalPortfolioPolicy",
        "ScientificFederationPortfolioEntry",
        "GlobalPortfolioEvent",
        "GlobalResearchPortfolioRecord",
        "GlobalPortfolioMetrics",
        "GlobalPortfolioAdaptationResult",
        "GlobalResearchPortfolioEngine",
        "validate_global_research_portfolio_record",
        "validate_n18_public_api",
    )

    missing = [
        name
        for name in required
        if not hasattr(module, name)
    ]

    if missing:
        raise AttributeError(
            "N18 public API missing: "
            + ", ".join(missing)
        )
