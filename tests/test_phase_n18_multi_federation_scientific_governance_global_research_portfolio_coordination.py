from __future__ import annotations

import pytest

from scientific_theory import (
    FederationPortfolioState,
    GlobalPortfolioAdaptationResult,
    GlobalPortfolioPolicy,
    GlobalPortfolioState,
    GlobalResearchPortfolioEngine,
    ScientificFederationPortfolioEntry,
    validate_global_research_portfolio_record,
)


def federations():
    return (
        ScientificFederationPortfolioEntry(
            federation_id="FEDERATION-A",
            objective="Prime information science",
            strategy_sha256="strategy-a",
            global_alignment=0.95,
            diversity_value=0.75,
            evidence_maturity=0.90,
            coordination_value=0.85,
            resilience_value=0.90,
            estimated_allocation=5.0,
            domains=("number_theory", "ai_science"),
            complementary_federation_ids=("FEDERATION-C",),
        ),
        ScientificFederationPortfolioEntry(
            federation_id="FEDERATION-B",
            objective="Broad exploratory science",
            strategy_sha256="strategy-b",
            global_alignment=0.55,
            diversity_value=0.90,
            evidence_maturity=0.45,
            coordination_value=0.40,
            resilience_value=0.50,
            estimated_allocation=9.0,
            domains=("exploration",),
        ),
        ScientificFederationPortfolioEntry(
            federation_id="FEDERATION-C",
            objective="Scientific methodology and validation",
            strategy_sha256="strategy-c",
            global_alignment=0.90,
            diversity_value=0.95,
            evidence_maturity=0.85,
            coordination_value=0.95,
            resilience_value=0.95,
            estimated_allocation=4.0,
            domains=("methodology", "validation"),
            complementary_federation_ids=("FEDERATION-A",),
        ),
    )


def registered():
    engine = GlobalResearchPortfolioEngine()
    portfolio = engine.register(
        portfolio_id="GLOBAL-PORTFOLIO-1",
        federation_memory_sha256="federation-memory-n17",
        federations=federations(),
    )
    return engine, portfolio


def active():
    engine, portfolio = registered()
    return engine, engine.start(portfolio=portfolio)


def test_01_register_planned_and_sealed():
    _, portfolio = registered()
    assert portfolio.state is GlobalPortfolioState.PLANNED
    assert len(portfolio.portfolio_sha256) == 64


def test_02_order_deterministic():
    engine = GlobalResearchPortfolioEngine()
    portfolio = engine.register(
        portfolio_id="P",
        federation_memory_sha256="M",
        federations=(
            federations()[2],
            federations()[0],
            federations()[1],
        ),
    )
    assert [
        item.federation_id
        for item in portfolio.federations
    ] == [
        "FEDERATION-A",
        "FEDERATION-B",
        "FEDERATION-C",
    ]


def test_03_duplicate_federation_rejected():
    engine = GlobalResearchPortfolioEngine()
    with pytest.raises(ValueError):
        engine.register(
            portfolio_id="P",
            federation_memory_sha256="M",
            federations=(
                federations()[0],
                federations()[0],
            ),
        )


def test_04_unknown_complement_rejected():
    engine = GlobalResearchPortfolioEngine()
    with pytest.raises(ValueError):
        engine.register(
            portfolio_id="P",
            federation_memory_sha256="M",
            federations=(
                ScientificFederationPortfolioEntry(
                    federation_id="A",
                    objective="a",
                    strategy_sha256="s",
                    complementary_federation_ids=("MISSING",),
                ),
            ),
        )


def test_05_unknown_conflict_rejected():
    engine = GlobalResearchPortfolioEngine()
    with pytest.raises(ValueError):
        engine.register(
            portfolio_id="P",
            federation_memory_sha256="M",
            federations=(
                ScientificFederationPortfolioEntry(
                    federation_id="A",
                    objective="a",
                    strategy_sha256="s",
                    conflicting_federation_ids=("MISSING",),
                ),
            ),
        )


def test_06_self_complement_rejected():
    with pytest.raises(ValueError):
        ScientificFederationPortfolioEntry(
            federation_id="A",
            objective="a",
            strategy_sha256="s",
            complementary_federation_ids=("A",),
        )


def test_07_self_conflict_rejected():
    with pytest.raises(ValueError):
        ScientificFederationPortfolioEntry(
            federation_id="A",
            objective="a",
            strategy_sha256="s",
            conflicting_federation_ids=("A",),
        )


def test_08_overlap_rejected():
    with pytest.raises(ValueError):
        ScientificFederationPortfolioEntry(
            federation_id="A",
            objective="a",
            strategy_sha256="s",
            complementary_federation_ids=("B",),
            conflicting_federation_ids=("B",),
        )


def test_09_start():
    engine, portfolio = registered()
    assert engine.start(
        portfolio=portfolio
    ).state is GlobalPortfolioState.ACTIVE


def test_10_nonplanned_cannot_start():
    engine, portfolio = active()
    with pytest.raises(ValueError):
        engine.start(portfolio=portfolio)


def test_11_pause_resume():
    engine, portfolio = active()
    portfolio = engine.pause(portfolio=portfolio)
    assert portfolio.state is GlobalPortfolioState.PAUSED
    portfolio = engine.resume(portfolio=portfolio)
    assert portfolio.state is GlobalPortfolioState.ACTIVE


def test_12_pause_disabled():
    engine, portfolio = active()
    with pytest.raises(ValueError):
        engine.pause(
            portfolio=portfolio,
            policy=GlobalPortfolioPolicy(
                allow_pause_resume=False,
            ),
        )


def test_13_score_combines_factors():
    score = GlobalResearchPortfolioEngine.calculate_global_score(
        global_alignment=0.5,
        diversity_value=0.4,
        evidence_maturity=0.3,
        coordination_value=0.2,
        resilience_value=0.1,
        estimated_allocation=5.0,
    )
    assert score == pytest.approx(1.5)


def test_14_cost_weight_affects_score():
    score = GlobalResearchPortfolioEngine.calculate_global_score(
        global_alignment=1.0,
        diversity_value=1.0,
        evidence_maturity=1.0,
        coordination_value=1.0,
        resilience_value=1.0,
        estimated_allocation=4.0,
        policy=GlobalPortfolioPolicy(
            cost_weight=0.5,
        ),
    )
    assert score == pytest.approx(3.0)


def test_15_adaptation_selects_top_two():
    engine, portfolio = registered()
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
        ),
    )
    assert result.active_federation_ids == (
        "FEDERATION-A",
        "FEDERATION-C",
    )
    assert result.deferred_federation_ids == (
        "FEDERATION-B",
    )


def test_16_allocation_limit():
    engine, portfolio = registered()
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_total_allocation=4.0,
        ),
    )
    assert result.active_federation_ids == (
        "FEDERATION-C",
    )


def test_17_maximum_active():
    engine, portfolio = registered()
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=1,
        ),
    )
    assert result.active_federation_ids == (
        "FEDERATION-C",
    )


def test_18_infeasible_floor():
    engine, portfolio = registered()
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            portfolio=portfolio,
            policy=GlobalPortfolioPolicy(
                minimum_active_federations=2,
                maximum_total_allocation=2.0,
            ),
        )


def test_19_tie_break_deterministic():
    engine = GlobalResearchPortfolioEngine()
    portfolio = engine.register(
        portfolio_id="P",
        federation_memory_sha256="M",
        federations=(
            ScientificFederationPortfolioEntry(
                "B",
                "b",
                "sb",
                global_alignment=1.0,
            ),
            ScientificFederationPortfolioEntry(
                "A",
                "a",
                "sa",
                global_alignment=1.0,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=1,
        ),
    )
    assert result.active_federation_ids == ("A",)


def test_20_conflicting_federations_not_active_together():
    engine = GlobalResearchPortfolioEngine()
    portfolio = engine.register(
        portfolio_id="P",
        federation_memory_sha256="M",
        federations=(
            ScientificFederationPortfolioEntry(
                "A",
                "a",
                "sa",
                global_alignment=1.0,
                conflicting_federation_ids=("B",),
            ),
            ScientificFederationPortfolioEntry(
                "B",
                "b",
                "sb",
                global_alignment=0.9,
                conflicting_federation_ids=("A",),
            ),
            ScientificFederationPortfolioEntry(
                "C",
                "c",
                "sc",
                global_alignment=0.8,
            ),
        ),
    )
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
        ),
    )
    assert result.active_federation_ids == ("A", "C")


def test_21_retired_excluded():
    engine, portfolio = registered()
    portfolio = engine.change_federation_state(
        portfolio=portfolio,
        federation_id="FEDERATION-C",
        to_state=FederationPortfolioState.RETIRED,
        reason="retire",
        policy=GlobalPortfolioPolicy(
            minimum_active_federations=0,
        ),
    )
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=1,
        ),
    )
    assert result.active_federation_ids == (
        "FEDERATION-A",
    )


def test_22_retired_terminal():
    engine, portfolio = registered()
    portfolio = engine.change_federation_state(
        portfolio=portfolio,
        federation_id="FEDERATION-A",
        to_state=FederationPortfolioState.RETIRED,
        reason="retire",
        policy=GlobalPortfolioPolicy(
            minimum_active_federations=0,
        ),
    )
    with pytest.raises(ValueError):
        engine.change_federation_state(
            portfolio=portfolio,
            federation_id="FEDERATION-A",
            to_state=FederationPortfolioState.ACTIVE,
            reason="restore",
            policy=GlobalPortfolioPolicy(
                minimum_active_federations=0,
            ),
        )


def test_23_active_floor_protected():
    engine, portfolio = active()
    portfolio = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=1,
        ),
    ).portfolio

    federation_id = next(
        item.federation_id
        for item in portfolio.federations
        if item.state is FederationPortfolioState.ACTIVE
    )

    with pytest.raises(ValueError):
        engine.change_federation_state(
            portfolio=portfolio,
            federation_id=federation_id,
            to_state=FederationPortfolioState.DEFERRED,
            reason="remove final active federation",
        )


def test_24_unknown_federation():
    engine, portfolio = registered()
    with pytest.raises(KeyError):
        engine.change_federation_state(
            portfolio=portfolio,
            federation_id="MISSING",
            to_state=FederationPortfolioState.ACTIVE,
            reason="x",
        )


def test_25_metrics():
    engine, portfolio = registered()
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
        ),
    )
    metrics = result.metrics
    assert metrics.federation_count == 3
    assert metrics.active_count == 2
    assert metrics.deferred_count == 1
    assert metrics.active_total_allocation == pytest.approx(9.0)
    assert metrics.active_domain_count == 4


def test_26_hash_changes():
    engine, portfolio = registered()
    first = portfolio.portfolio_sha256
    portfolio = engine.start(portfolio=portfolio)
    assert portfolio.portfolio_sha256 != first


def test_27_event_chain():
    engine, portfolio = active()
    validate_global_research_portfolio_record(
        portfolio
    )
    assert all(
        portfolio.events[index].parent_event_sha256
        == portfolio.events[index - 1].event_sha256
        for index in range(1, len(portfolio.events))
    )


def test_28_complete():
    engine, portfolio = active()
    portfolio = engine.complete(
        portfolio=portfolio
    )
    assert portfolio.state is GlobalPortfolioState.COMPLETED


def test_29_stop():
    engine, portfolio = active()
    portfolio = engine.stop(
        portfolio=portfolio,
        reason="strategic stop",
    )
    assert portfolio.state is GlobalPortfolioState.STOPPED


def test_30_cancel():
    engine, portfolio = registered()
    portfolio = engine.cancel(
        portfolio=portfolio,
        reason="withdrawn",
    )
    assert portfolio.state is GlobalPortfolioState.CANCELLED


def test_31_completed_cannot_cancel():
    engine, portfolio = active()
    portfolio = engine.complete(
        portfolio=portfolio
    )
    with pytest.raises(ValueError):
        engine.cancel(
            portfolio=portfolio,
            reason="too late",
        )


def test_32_invalid_policy_bounds():
    with pytest.raises(ValueError):
        GlobalPortfolioPolicy(
            minimum_active_federations=3,
            maximum_active_federations=2,
        )


def test_33_negative_weight():
    with pytest.raises(ValueError):
        GlobalPortfolioPolicy(
            cost_weight=-1.0,
        )


def test_34_federation_state_vocabulary_no_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in FederationPortfolioState
    }
    assert forbidden.isdisjoint(values)


def test_35_global_state_vocabulary_no_truth():
    forbidden = {
        "true",
        "proven",
        "confirmed",
        "accepted_truth",
        "scientifically_proven",
    }
    values = {
        state.value
        for state in GlobalPortfolioState
    }
    assert forbidden.isdisjoint(values)


def test_36_high_score_not_truth_state():
    item = ScientificFederationPortfolioEntry(
        federation_id="A",
        objective="a",
        strategy_sha256="s",
        global_alignment=1.0,
        evidence_maturity=1.0,
    )
    assert item.state is FederationPortfolioState.PROPOSED


def test_37_adaptation_while_paused():
    engine, portfolio = active()
    portfolio = engine.pause(
        portfolio=portfolio
    )
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
        ),
    )
    assert result.active_federation_ids == (
        "FEDERATION-A",
        "FEDERATION-C",
    )


def test_38_adaptation_after_completion_rejected():
    engine, portfolio = active()
    portfolio = engine.complete(
        portfolio=portfolio
    )
    with pytest.raises(ValueError):
        engine.adapt_portfolio(
            portfolio=portfolio
        )


def test_39_result_type():
    engine, portfolio = registered()
    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
        ),
    )
    assert isinstance(
        result,
        GlobalPortfolioAdaptationResult,
    )


def test_40_global_portfolio_smoke():
    engine, portfolio = active()

    result = engine.adapt_portfolio(
        portfolio=portfolio,
        policy=GlobalPortfolioPolicy(
            maximum_active_federations=2,
            maximum_total_allocation=9.0,
            cost_weight=0.05,
        ),
        reason=(
            "coordinate multiple scientific federations "
            "from N17 federated strategy"
        ),
    )

    validate_global_research_portfolio_record(
        result.portfolio
    )

    assert result.active_federation_ids == (
        "FEDERATION-A",
        "FEDERATION-C",
    )
    assert result.deferred_federation_ids == (
        "FEDERATION-B",
    )
    assert result.metrics.active_count == 2
    assert (
        result.metrics.active_total_allocation
        == pytest.approx(9.0)
    )
